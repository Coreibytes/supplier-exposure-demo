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


def _result(owner):
    return {"results": [{"url": "https://a.com/x", "title": f"Acme Cloud is a subsidiary of {owner}", "description": ""},
                        {"url": "https://b.org/y", "title": f"{owner} acquired Acme Cloud", "description": ""}]}


def _client(tmp, transport, **kw):
    return Nimble(api_key="k", cache_dir=Path(tmp) / "cache", transport=transport, sleep=lambda s: None, **kw)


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
    return {"injected": "conflicting duplicate, schema violation, unrequested vendor, one vendor never returned",
            "behavior": f"{len(clean)} rows used, {len(bad)} quarantined for a person; a vendor with no row at all is sent to review by pipeline.run",
            "passed": not clean and len(bad) == 4}


def contradictory_evidence():
    reg = {"kind": "parent", "parent": "Alpha Holdings", "as_of": "2026-01-01", "status": "ISSUED"}
    web = {"top": "beta", "sufficient": True, "top_domains": 2, "urls": ["https://a.com", "https://b.org"]}
    accept, path, _ = decision.route("Acme Cloud", reg, web)
    d = decision.finalize(PAYEES[0], {}, reg, web, path, None,
                          agent_row={"relationship": "subsidiary_or_division", "ultimate_parent": "Beta Corp"}, verification={"status": "cited"})
    kinds = {e["type"] for e in d["evidence"]}
    return {"injected": "registry says Alpha, two web sources say Beta", "behavior": f"not auto-accepted ({path}); both kept in the record {sorted(kinds)}; "
            f"needs_review={d['needs_review']}", "passed": not accept and {"registry", "web_search"} <= kinds and d["needs_review"]}


def stale_cache():
    with tempfile.TemporaryDirectory() as t:
        led = Ledger(str(Path(t) / "l.db"))
        led.record("V1", "web", {"top": "oldco"})
        fresh = led.done("V1", "web", max_age_s=90 * 86400)
        stale = led.done("V1", "web", max_age_s=90 * 86400, now=__import__("time").time() + 120 * 86400)
        return {"injected": "evidence recorded 120 days ago, freshness policy 90 days",
                "behavior": "within policy it is reused; past policy it is treated as not done and re-verified",
                "passed": fresh is not None and stale is None}


def bad_override_rolled_back():
    with tempfile.TemporaryDirectory() as t:
        led = Ledger(str(Path(t) / "l.db"))
        led.save_decision("V1", {"parent": "x", "grade": "cited", "needs_review": True, "review_reason": "r", "path": "p"})
        led.resolve("V1", "right-parent", "checked filing", "analyst_a")
        led.override_again("V1", "wrong-parent", "typo", "analyst_b")
        led.rollback("V1", "lead", "wrong entity")
        cur = led.decisions()["V1"]["override"]["parent"]
        ok, _ = led.verify_audit()
        actions = [r[0] for r in led.db.execute("SELECT action FROM audit ORDER BY seq")]
        return {"injected": "second analyst overrides with the wrong parent", "behavior": f"rollback restored '{cur}'; audit chain intact={ok}; "
                f"history: {actions}", "passed": cur == "right-parent" and ok and actions.count("override") == 2 and "rollback" in actions}


def api_unavailable():
    with tempfile.TemporaryDirectory() as t:
        led = Ledger(str(Path(t) / "l.db"))
        c, r = _fake_run(t, lambda m, p, b: (503, {}, "down"), led)
        saved = led.db.execute("SELECT COUNT(*) FROM decision").fetchone()[0]
        return {"injected": "Nimble returns 503 on every call", "behavior": f"run status '{r['status']}', {saved} vendors marked pending for review, nothing lost; "
                "a later run retries only those", "passed": r["status"] == "partial" and saved == 3}


def data_change_alert():
    base = {"V1": {"parent": "amazon", "grade": "verified"}, "V2": {"parent": "google", "grade": "verified"}, "V3": {"parent": "x", "grade": "verified"}}
    cur = {"V1": {"parent": "amazon", "grade": "verified"}, "V2": {"parent": "alphabet", "grade": "verified"}, "V3": {"parent": "x", "grade": "cited"}}
    a = recovery.compare_runs(base, cur)
    return {"injected": "same vendors, upstream sources changed between runs", "behavior": f"{len(a)} alerts: {[x['kind'] for x in a]}",
            "passed": [x["kind"] for x in a] == ["parent_changed", "grade_lowered"]}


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
