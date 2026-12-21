"""Small Nimble API client: auth, 10 QPS limiter, retry/backoff, 402/429 handling,
a request cache for replay, and a usage meter. Standard library only."""
from __future__ import annotations

import hashlib
import json
import os
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE = "https://api.nimbleway.com"


class NimbleError(Exception):
    def __init__(self, status: int, body: str):
        super().__init__(f"HTTP {status}: {body[:300]}")
        self.status = status
        self.body = body


class AllowanceExhausted(NimbleError):
    """402: the monthly free allowance is spent. Never retried."""


class Usage:
    """What was spent, so every strategy can report cost in units and dollars."""

    def __init__(self):
        self.search_calls = {"lite": 0, "standard": 0}
        self.agent_runs = {}  # effort -> count
        self.cache_hits = 0

    def to_dict(self):
        return {"search_calls": dict(self.search_calls), "agent_runs": dict(self.agent_runs),
                "cache_hits": self.cache_hits}


class Limiter:
    def __init__(self, qps: float = 8.0):
        self.min_gap = 1.0 / qps
        self.last = 0.0
        self.lock = threading.Lock()

    def wait(self):
        with self.lock:
            now = time.monotonic()
            sleep = self.last + self.min_gap - now
            if sleep > 0:
                time.sleep(sleep)
            self.last = time.monotonic()


class Nimble:
    def __init__(self, api_key=None, cache_dir="runs/cache", replay=False, transport=None,
                 sleep=time.sleep):
        self.api_key = api_key or os.environ.get("NIMBLE_API_KEY", "")
        self.cache_dir = Path(cache_dir)
        self.replay = replay
        self.transport = transport or self._http
        self.limiter = Limiter()
        self.sleep = sleep
        self.usage = Usage()

    # ---- transport -------------------------------------------------
    def _http(self, method, path, body):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(BASE + path, data=data, method=method, headers={
            "Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.status, dict(r.headers), r.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, dict(e.headers), e.read().decode()

    def _call(self, method, path, body=None, retries=4):
        """Retry 429 (honour Retry-After) and 5xx with backoff; 402 and 4xx fail fast."""
        for attempt in range(retries + 1):
            self.limiter.wait()
            status, headers, text = self.transport(method, path, body)
            if status < 300:
                return json.loads(text) if text else {}
            if status == 402:
                raise AllowanceExhausted(status, text)
            if status == 429 or status >= 500:
                if attempt == retries:
                    break
                delay = float(headers.get("Retry-After", 0) or 0) or 2 ** attempt
                self.sleep(delay)
                continue
            raise NimbleError(status, text)
        raise NimbleError(status, text)

    # ---- cache -----------------------------------------------------
    def _key(self, kind, payload):
        blob = json.dumps([kind, payload], sort_keys=True)
        return hashlib.sha256(blob.encode()).hexdigest()[:24]

    def _cached(self, kind, payload, fn):
        path = self.cache_dir / f"{kind}-{self._key(kind, payload)}.json"
        if path.exists():
            self.usage.cache_hits += 1
            return json.loads(path.read_text())
        if self.replay:
            raise FileNotFoundError(f"replay mode and no cached {kind} for {payload}")
        out = fn()
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(out, indent=1, sort_keys=True))
        return out

    # ---- Search ----------------------------------------------------
    def search(self, query, max_results=8, depth="lite", **extra):
        payload = {"query": query, "max_results": max_results, "search_depth": depth, **extra}

        def go():
            t0 = time.time()
            out = self._call("POST", "/v2/search", payload)
            out["_elapsed_s"] = round(time.time() - t0, 2)
            return out

        out = self._cached("search", payload, go)
        self.usage.search_calls[depth] += 1  # counted per logical call, billed once when first made
        return out

    # ---- Web Search Agent -------------------------------------------
    def agent_run(self, *, agent_name, input, input_data, output_schema, skill, goals,
                  use_case="enrichment", effort="high", poll_s=15, timeout_s=1800):
        payload = {"agent_name": agent_name, "use_case": use_case, "effort": effort, "skill": skill,
                   "goals": goals, "input": input, "input_data": input_data,
                   "output_schema": output_schema}

        def go():
            t0 = time.time()
            run = self._call("POST", "/v2/agents/runs", payload)
            agent_id, run_id = run["web_search_agent_id"], run["id"]
            while run.get("is_active"):
                if time.time() - t0 > timeout_s:
                    raise TimeoutError(f"run {run_id} active for over {timeout_s}s")
                self.sleep(poll_s)
                run = self._call("GET", f"/v2/agents/{agent_id}/runs/{run_id}")
            if run.get("status") != "completed":
                raise NimbleError(422, f"run ended as {run.get('status')}: {json.dumps(run)[:300]}")
            result = self._call("GET", f"/v2/agents/{agent_id}/runs/{run_id}/result")
            result["_elapsed_s"] = round(time.time() - t0, 1)
            result["_run_id"] = run_id
            return result

        out = self._cached("agent", payload, go)
        self.usage.agent_runs[effort] = self.usage.agent_runs.get(effort, 0) + 1
        return out
