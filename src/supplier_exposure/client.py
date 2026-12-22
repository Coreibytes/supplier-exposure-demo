"""Small Nimble API client: auth, 10 QPS limiter, retry/backoff, 402/429 handling,
a request cache for replay, and a usage meter. Standard library only."""
from __future__ import annotations

import copy
import hashlib
import json
import math
import os
import tempfile
import threading
import time
import urllib.error
import urllib.request
from email.utils import parsedate_to_datetime
from pathlib import Path

BASE = "https://api.nimbleway.com"


class NimbleError(Exception):
    def __init__(self, status: int, body: str):
        super().__init__(f"HTTP {status}: {body[:300]}")
        self.status = status
        self.body = body


class AllowanceExhausted(NimbleError):
    """402: the monthly free allowance is spent. Never retried."""


class BudgetExceeded(Exception):
    """A hard spend guard tripped before the call was made."""


class Budget:
    """Reserve one unit per potentially billable POST, including retries.
    The legacy billed counter is an upper bound, not a provider invoice."""

    def __init__(self, agent_runs=None, api_calls=None):
        self.limits = {"agent_runs": agent_runs, "api_calls": api_calls}
        self.billed = {"agent_runs": 0, "api_calls": 0}
        self._lock = threading.Lock()

    def charge(self, kind, n=1):
        with self._lock:
            lim = self.limits[kind]
            if lim is not None and self.billed[kind] + n > lim:
                raise BudgetExceeded(f"{kind} budget {lim} would be exceeded ({self.billed[kind]} already reserved)")
            self.billed[kind] += n


class Usage:
    """What was spent, so every strategy can report cost in units and dollars."""

    def __init__(self):
        self.search_calls = {"lite": 0, "standard": 0}
        self.extract_calls = 0
        self.agent_runs = {}  # effort -> count
        self.cache_hits = 0

    def to_dict(self):
        return {"search_calls": dict(self.search_calls), "extract_calls": self.extract_calls,
                "agent_runs": dict(self.agent_runs), "cache_hits": self.cache_hits}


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


def _retry_delay(headers, attempt):
    value = next((v for k, v in headers.items() if k.lower() == "retry-after"), None)
    if value is not None:
        try:
            seconds = float(value)
            if math.isfinite(seconds) and seconds >= 0:
                return seconds
        except (TypeError, ValueError):
            try:
                return max(0, parsedate_to_datetime(value).timestamp() - time.time())
            except (TypeError, ValueError, OverflowError):
                pass
    return 2 ** attempt


class Nimble:
    def __init__(self, api_key=None, cache_dir="runs/cache", replay=False, transport=None,
                 sleep=time.sleep, budget=None):
        self.budget = budget or Budget()
        self.api_key = api_key or os.environ.get("NIMBLE_API_KEY", "")
        self.cache_dir = Path(cache_dir)
        self.replay = replay
        self.transport = transport or self._http
        self.limiter = Limiter()
        self.sleep = sleep
        self.usage = Usage()
        self._exhausted = threading.Event()
        self._max_age_s = None

    def with_cache_age(self, max_age_s):
        """Scope freshness to one run while sharing its budget, limiter and usage."""
        client = copy.copy(self)
        client._max_age_s = max_age_s
        return client

    # ---- transport -------------------------------------------------
    def _http(self, method, path, body):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(BASE + path, data=data, method=method, headers={
            "Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.status, dict(r.headers), r.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, dict(e.headers), e.read().decode()
        except (TimeoutError, urllib.error.URLError, ConnectionError, OSError) as e:
            return 599, {}, f"network error: {e}"  # treated like a 5xx: retried with backoff, then surfaced

    def _call(self, method, path, body=None, retries=4):
        """Agent creation is non-idempotent. Only a definite rejection is safe to retry."""
        creating = method == "POST" and path == "/v2/agents/runs"
        for attempt in range(retries + 1):
            self.limiter.wait()
            if self._exhausted.is_set():
                raise AllowanceExhausted(402, "allowance already exhausted")
            if method == "POST":
                self.budget.charge("agent_runs" if creating else "api_calls")
            status, headers, text = self.transport(method, path, body)
            if status < 300:
                return json.loads(text) if text else {}
            if status == 402:
                self._exhausted.set()
                raise AllowanceExhausted(status, text)
            if status == 429 or (status >= 500 and not creating):
                if attempt == retries:
                    break
                self.sleep(_retry_delay(headers, attempt))
                continue
            raise NimbleError(status, text)
        raise NimbleError(status, text)

    # ---- cache -----------------------------------------------------
    def _key(self, kind, payload):
        blob = json.dumps([kind, payload], sort_keys=True)
        return hashlib.sha256(blob.encode()).hexdigest()[:24]

    def _cached(self, kind, payload, fn):
        path = self.cache_dir / f"{kind}-{self._key(kind, payload)}.json"
        if path.exists() and (self.replay or self._max_age_s is None or
                              time.time() - path.stat().st_mtime < self._max_age_s):
            self.usage.cache_hits += 1
            return json.loads(path.read_text())
        if self.replay:
            raise FileNotFoundError(f"replay mode and no cached {kind} for {payload}")
        out = fn()
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        # Readers should only see complete responses, including after an interrupted refresh.
        with tempfile.NamedTemporaryFile(mode="w", dir=self.cache_dir, delete=False) as tmp:
            try:
                json.dump(out, tmp, indent=1, sort_keys=True)
                tmp.close()
                os.replace(tmp.name, path)
            finally:
                Path(tmp.name).unlink(missing_ok=True)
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
        self.usage.search_calls[depth] += 1  # logical calls, including cache hits
        return out

    # ---- Extract (used to re-open a cited page and check what it says) ----
    def extract(self, url):
        payload = {"url": url, "formats": ["markdown"]}

        def go():
            return self._call("POST", "/v2/extract", payload)

        try:
            out = self._cached("extract", payload, go)
        except AllowanceExhausted:
            raise
        except NimbleError as e:  # a page that cannot be read is a result, not a crash
            if e.status == 429 or e.status >= 500:
                raise
            out = {"status": "error", "error": str(e)[:200], "data": {}}
        self.usage.extract_calls += 1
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
