"""Failure scenarios that run offline against the real client, ledger and pipeline code, with the
failure injected at the network edge. `python -m supplier_exposure.scenarios` prints what happened;
the same functions are asserted in tests/test_scenarios.py."""
from __future__ import annotations

import json
import tempfile
from pathlib import Path
from unittest import mock

from . import decision, pipeline, recovery
from .client import AllowanceExhausted, Budget, BudgetExceeded, Nimble, NimbleError
from .ledger import Ledger

OK = (200, {}, json.dumps({"results": [], "total_results": 0}))
PAYEES = [{"payee_id": f"V{i}", "payee_name": n, "category": "x", "annual_spend_usd": 1000}
          for i, n in enumerate(["Acme Cloud", "Borealis Data", "Cobalt Labs"], 1)]


def _result(owner, name="Acme Cloud"):
    return {"results": [{"url": "https://a.com/x", "title": f"{name} is a subsidiary of {owner}", "description": ""},
                        {"url": "https://b.org/y", "title": f"{owner} acquired {name}", "description": ""}]}


def _client(tmp, transport, **kw):
    return Nimble(api_key="k", cache_dir=Path(tmp) / "cache", transport=transport, sleep=lambda s: None, **kw)


def fake_api(owner="BigCo", agent_rows=None, fail_for=None, counter=None):
    """Transport that behaves like the Nimble endpoints: search, extract, agent runs."""
    def t(method, path, body):
        if counter is not None:
            counter.append((method, path, (body or {}).get("query")))
        if path == "/v2/search":
            q = body["query"]
            if fail_for and fail_for in q:
                return 503, {}, "down"
            if owner is None:
                return 200, {}, json.dumps({"results": []})
            return 200, {}, json.dumps(_result(owner, q.split(" ultimate parent")[0]))
        if path == "/v2/extract":
            return 200, {}, json.dumps({"data": {"markdown": ""}})
        if path == "/v2/agents/runs":
            return 200, {}, json.dumps({"web_search_agent_id": "a", "id": "r", "is_active": False, "status": "completed"})
        if path.endswith("/result"):
            return 200, {}, json.dumps({"output": {"content": agent_rows or []}})
        return 404, {}, "?"
    return t


def rate_limit():
    with tempfile.TemporaryDirectory() as t:
        calls, sleeps = [], []
        resp = [(429, {"Retry-After": "2"}, "slow"), (429, {}, "slow"), OK]
        c = Nimble(api_key="k", cache_dir=t, transport=lambda m, p, b: (calls.append(1), resp.pop(0))[1], sleep=sleeps.append)
        c.search("x")
        return {"injected": "two 429 responses", "behavior": f"waited {sleeps} s then succeeded on call {len(calls)}",
                "passed": len(calls) == 3 and sleeps[0] == 2.0}


def budget_exhausted():
    with tempfile.TemporaryDirectory() as t:
        calls = []
        c = _client(t, lambda m, p, b: (calls.append(1), OK)[1], budget=Budget(api_calls=0))
        try:
            c.search("x")
            stopped = False
        except BudgetExceeded:
            stopped = True
        return {"injected": "api_calls budget of 0", "behavior": f"refused before any network call ({len(calls)} calls made)",
                "passed": stopped and not calls}


def _fake_run(tmp, transport, ledger, payees=PAYEES, **kw):
    c = _client(tmp, transport)
    with mock.patch("supplier_exposure.registry.lookup", return_value=None):
        return c, pipeline.run(c, payees, {}, ledger, agent_log={p["payee_id"]: {"payee_id": p["payee_id"], "payee_name": p["payee_name"],
                               "relationship": "cannot_verify"} for p in payees}, **kw)


def crash_and_resume():
    with tempfile.TemporaryDirectory() as t:
        led = Ledger(str(Path(t) / "l.db"))
        n = {"calls": 0}

        def crashing(m, p, b):
            n["calls"] += 1
            if n["calls"] == 3:
                raise KeyboardInterrupt("process killed")
            return 200, {}, json.dumps(_result("BigCo"))
        try:
            _fake_run(t, crashing, led)
        except KeyboardInterrupt:
            pass
        done_before = [p["payee_id"] for p in PAYEES if led.done(p["payee_id"], "web")]
        n2 = {"calls": 0}

        def healthy(m, p, b):
            n2["calls"] += 1
            return 200, {}, json.dumps(_result("BigCo"))
        _fake_run(t, healthy, led)
        n_dec = led.db.execute("SELECT COUNT(*) FROM decision").fetchone()[0]
        return {"injected": "process killed during vendor 3", "behavior": f"resumed: {len(done_before)} vendors already done were not re-fetched; "
                f"{n2['calls']} new call(s); {n_dec} decisions, no duplicates",
                "passed": len(done_before) == 2 and n2["calls"] == 1 and n_dec == 3}


def duplicate_and_missing_agent_rows():
    ask = {"V1", "V2", "V3"}
    rows = [{"payee_id": "V1", "payee_name": "Acme Cloud", "relationship": "subsidiary_or_division", "ultimate_parent": "BigCo"},
            {"payee_id": "V1", "payee_name": "Acme Cloud", "relationship": "subsidiary_or_division", "ultimate_parent": "OtherCo"},
            {"payee_id": "V2", "payee_name": "Borealis Data", "relationship": "sold_to_someone"},
            {"payee_id": "V9", "payee_name": "Stranger", "relationship": "independent", "ultimate_parent": "x"}]
    clean, bad = recovery.validate_rows(rows, ask)
    with tempfile.TemporaryDirectory() as t:
        led = Ledger(str(Path(t) / "l.db"))
        good = [{"payee_id": "V1", "payee_name": "Acme Cloud", "relationship": "independent", "ultimate_parent": "Acme Cloud", "source_url": ""},
                {"payee_id": "V2", "payee_name": "Borealis Data", "relationship": "independent", "ultimate_parent": "Borealis Data", "source_url": ""}]
        c = _client(t, fake_api(owner=None, agent_rows=good))
        with mock.patch("supplier_exposure.registry.lookup", return_value=None):
            r = pipeline.run(c, PAYEES, {}, led, agent_log={})
    v3 = r["decisions"]["V3"]
    return {"injected": "conflicting duplicate, schema violation, unrequested vendor (validator); agent run that never returns vendor V3 (full pipeline)",
            "behavior": f"validator: {len(clean)} rows used, {len(bad)} quarantined; pipeline: V3 needs_review={v3['needs_review']} ('{v3['review_reason']}')",
            "passed": not clean and len(bad) == 4 and v3["needs_review"] and "did not return" in v3["review_reason"]}


def contradictory_evidence():
    reg = {"entity": "ACME CLOUD INC", "lei": "L1", "parent": "ALPHA HOLDINGS", "last_update": "2026-01-01", "status": "ISSUED", "direct_parent": None}
    row = [{"payee_id": "V1", "payee_name": "Acme Cloud", "relationship": "subsidiary_or_division", "ultimate_parent": "BigCo", "source_url": ""}]
    with tempfile.TemporaryDirectory() as t:
        led = Ledger(str(Path(t) / "l.db"))
        with mock.patch("supplier_exposure.registry.lookup", return_value=reg):
            pipeline.run(_client(t, fake_api(owner="BigCo", agent_rows=row)), PAYEES[:1], {}, led, agent_log={})
        d = led.decisions()["V1"]
        queue = led.open_reviews()
    kinds = {e["type"] for e in d["evidence"]}
    return {"injected": "registry says Alpha Holdings; two web sources and the agent say BigCo (full pipeline)",
            "behavior": f"not auto-accepted (path {d['path']}); both sides kept in the record {sorted(kinds)}; flags {d.get('flags')}; in review queue: {bool(queue)}",
            "passed": d["path"].startswith("conflict") and {"registry", "web_search"} <= kinds and bool(queue)}


def stale_cache():
    with tempfile.TemporaryDirectory() as t:
        led = Ledger(str(Path(t) / "l.db"))
        calls = []
        def run(max_age):
            c = Nimble(api_key="k", cache_dir=Path(t) / "cache", transport=fake_api(counter=calls), sleep=lambda s: None)
            with mock.patch("supplier_exposure.registry.lookup", return_value=None):
                pipeline.run(c, PAYEES, {}, led, agent_log={}, max_age_s=max_age)
            n = len([x for x in calls if x[1] == "/v2/search"]); calls.clear(); return n
        first = run(None)
        within = run(90 * 86400)       # same disk cache, evidence within policy
        expired = run(0)               # expire both the ledger steps and disk responses
        return {"injected": "freshness policy applied to evidence already on file", "behavior": f"first run {first} searches; within policy {within}; past policy {expired} (re-verified, not reused)",
                "passed": first == 3 and within == 0 and expired == 3}


def bad_override_rolled_back():
    with tempfile.TemporaryDirectory() as t:
        led = Ledger(str(Path(t) / "l.db"))
        led.save_decision("V1", {"parent": "x", "grade": "cited", "needs_review": True, "review_reason": "r", "path": "p"})
        led.resolve("V1", "right-parent", "checked filing", "analyst_a")
        led.override_again("V1", "wrong-parent", "typo", "analyst_b")
        led.rollback("V1", "lead", "wrong entity")
        decision_row = led.decisions()["V1"]
        cur = decision_row["override"]["parent"]
        ok, _ = led.verify_audit()
        actions = [r[0] for r in led.db.execute("SELECT action FROM audit ORDER BY seq")]
        return {"injected": "second analyst overrides with the wrong parent", "behavior": f"rollback restored '{cur}'; audit chain intact={ok}; "
                f"history: {actions}", "passed": cur == "right-parent" and decision_row["resolved_by"] == "analyst_a"
                and ok and actions.count("override") == 2 and "rollback" in actions}


def api_unavailable():
    with tempfile.TemporaryDirectory() as t:
        led = Ledger(str(Path(t) / "l.db"))
        c1 = _client(t, fake_api(fail_for="Borealis"))
        with mock.patch("supplier_exposure.registry.lookup", return_value=None):
            r1 = pipeline.run(c1, PAYEES, {}, led, agent_log={p["payee_id"]: {"payee_id": p["payee_id"], "payee_name": p["payee_name"], "relationship": "cannot_verify"} for p in PAYEES})
            calls = []
            c2 = Nimble(api_key="k", cache_dir=Path(t) / "c2", transport=fake_api(counter=calls), sleep=lambda s: None)
            r2 = pipeline.run(c2, PAYEES, {}, led, agent_log={})
        retried = [x[2] for x in calls if x[1] == "/v2/search"]
        return {"injected": "Nimble returns 503 for one vendor's searches, then recovers", "behavior": f"first run status '{r1['status']}' (that vendor held for review, other work kept); resume made {len(retried)} search call(s), only for the failed vendor; final status '{r2['status']}'",
                "passed": r1["status"] == "partial" and len(retried) == 1 and "Borealis" in retried[0]
                and r2["status"] == "complete" and not led.open_reviews()}


def data_change_alert():
    outs = []
    for owner in ("BigCo", "OtherCo"):
        with tempfile.TemporaryDirectory() as t:
            led = Ledger(str(Path(t) / "l.db"))
            with mock.patch("supplier_exposure.registry.lookup", return_value=None):
                pipeline.run(_client(t, fake_api(owner=owner)), PAYEES, {}, led, agent_log={})
            outs.append(led.decisions())
    a = recovery.compare_runs(*outs)
    same = recovery.compare_runs(outs[0], outs[0])
    return {"injected": "same three vendors, upstream sources now name a different owner (two pipeline runs)", "behavior": f"{len(a)} alerts: {sorted({x['kind'] for x in a})}; comparing a run with itself gives {len(same)} alerts",
            "passed": len(a) == 3 and all(x["kind"] == "parent_changed" for x in a) and not same}


ALL = [rate_limit, budget_exhausted, crash_and_resume, duplicate_and_missing_agent_rows, contradictory_evidence,
       stale_cache, bad_override_rolled_back, api_unavailable, data_change_alert]


def run_all():
    out = []
    for f in ALL:
        r = f()
        out.append({"scenario": f.__name__, **r})
    return out


if __name__ == "__main__":
    res = run_all()
    Path("runs").mkdir(exist_ok=True)
    Path("runs/scenarios.json").write_text(json.dumps(res, indent=1))
    for r in res:
        print(("PASS " if r["passed"] else "FAIL ") + r["scenario"], "-", r["injected"], "=>", r["behavior"])
    if not all(r["passed"] for r in res):
        raise SystemExit(1)
