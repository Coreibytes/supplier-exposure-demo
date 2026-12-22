"""Production path: registry first, cheap web search second, agent only where the cheap
evidence is thin or conflicting, then re-open every cited page before trusting it."""
from __future__ import annotations

import math
import time
from concurrent.futures import ThreadPoolExecutor

from . import decision, evidence, extract, registry, strategies
from . import recovery
from .client import AllowanceExhausted, NimbleError
from .ledger import Ledger

BATCH = strategies.BATCH


def web_view(client, payee):
    res = client.search(f"{payee['payee_name']} ultimate parent company who owns", max_results=8, depth="lite")
    f = extract.findings(payee["payee_name"], res.get("results", []))
    f["sufficient"] = extract.sufficient(f)
    return f


def agent_rows(client, payees, agent_log=None, quarantine=None):
    """Return {payee_id: row} for the vendors, running agent batches of five. If `agent_log`
    (a dict of previously logged per-vendor agent rows) already has a vendor, reuse it; that is
    how policies are compared on identical agent outputs without paying twice."""
    out, todo = {}, []
    held = quarantine if quarantine is not None else []
    expected = {p["payee_id"]: p["payee_name"] for p in payees}
    for p in payees:
        pid = p["payee_id"]
        if agent_log and pid in agent_log:
            clean, bad = recovery.validate_rows([agent_log[pid]], {pid: expected[pid]})
            out.update(clean)
            held.extend(bad)
        else:
            todo.append(p)
    batches = [todo[i:i + BATCH] for i in range(0, len(todo), BATCH)]

    def one(batch):
        return client.agent_run(
            agent_name="supplier-parent-verifier", input="Establish the current ultimate parent of each vendor in input_data.",
            input_data=[{"payee_id": p["payee_id"], "payee_name": p["payee_name"], "category": p["category"]} for p in batch],
            output_schema=strategies.SCHEMA, skill=strategies.SKILL, goals=strategies.GOALS, effort="high")

    foreign = []
    with ThreadPoolExecutor(max_workers=4) as ex:
        for batch, res in zip(batches, ex.map(one, batches)):
            requested = {p["payee_id"]: p["payee_name"] for p in batch}
            output = res.get("output") if isinstance(res, dict) else None
            rows = output.get("content") if isinstance(output, dict) else None
            clean, bad = recovery.validate_rows(rows, requested)
            out.update(clean)
            held.extend(bad)
            foreign.extend(q["row"] for q in bad if q["why"] == "vendor was not in the request")
    # A row from another batch cannot supply or overwrite this vendor's answer.
    for row in foreign:
        pid = row["payee_id"]
        if pid in out and out[pid] != row:
            held.append({"row": out.pop(pid), "why": "conflicting response from another batch"})
    return out


def _unavailable(payee, escalated=False):
    return {"payee": payee["payee_name"], "path": "api_unavailable", "grade": "unproven", "parent": None,
            "needs_review": True, "review_reason": "Nimble unavailable; retry on resume",
            "escalated": escalated, "evidence": []}


def run(client, payees, aliases, ledger: Ledger, agent_log=None, replay_registry=False, evidence_policy="standard", max_age_s=None):
    t0 = time.time()
    results, escalate = {}, []
    if max_age_s is not None:
        client = client.with_cache_age(max_age_s)
    # stage 1: registry + web for everyone (cheap), recorded step by step so a crash resumes
    for p in payees:
        pid = p["payee_id"]
        reg = ledger.done(pid, "registry", max_age_s=max_age_s)
        if reg is None:
            reg = decision.registry_view(registry.lookup(p["payee_name"], replay=replay_registry, max_age_s=max_age_s))
            ledger.record(pid, "registry", reg)
        web = ledger.done(pid, "web", max_age_s=max_age_s)
        if web is None:
            try:
                web = web_view(client, p)
            except AllowanceExhausted:
                raise
            except NimbleError as e:  # API down: keep the work done so far, mark this one pending
                ledger.record(pid, "web", {"error": str(e)[:160]}, status="failed")
                results[pid] = _unavailable(p)
                continue
            ledger.record(pid, "web", web)
        accept, path, pk = decision.route(p["payee_name"], reg, web, evidence_policy)
        if accept:
            results[pid] = decision.finalize(p, aliases, reg, web, path, pk, evidence_policy=evidence_policy)
        else:
            escalate.append((p, reg, web, path))
    # stage 2: agent for the thin or conflicting ones
    quarantine = []
    rows = agent_rows(client, [e[0] for e in escalate], agent_log, quarantine)
    for p, reg, web, path in escalate:
        pid = p["payee_id"]
        row = rows.get(pid)
        if row is None:  # the agent did not return the row: an explicit miss, never silent
            d = decision.finalize(p, aliases, reg, web, path, None)
            d.update(review_reason="agent did not return this vendor", needs_review=True, escalated=True)
            results[pid] = d
            continue
        claim = [p["payee_name"], row["relationship"], row.get("ultimate_parent"), row.get("source_url")]
        saved = ledger.done(pid, "verify", max_age_s=max_age_s)
        if saved and saved.get("claim") == claim:
            v = saved["verification"]
        else:
            try:
                if row["relationship"] == "independent":
                    v = evidence.verify_independent(client, row.get("source_url"), p["payee_name"])
                else:
                    v = evidence.verify(client, row.get("source_url"), p["payee_name"], row.get("ultimate_parent"))
            except AllowanceExhausted:
                raise
            except NimbleError as exc:
                ledger.record(pid, "verify", {"error": str(exc)[:160]}, status="failed")
                results[pid] = _unavailable(p, escalated=True)
                continue
            ledger.record(pid, "verify", {"claim": claim, "verification": v})
        results[pid] = decision.finalize(p, aliases, reg, web, path, None, agent_row=row, verification=v, evidence_policy=evidence_policy)
    for pid, d in results.items():
        ledger.save_decision(pid, d)
    agent_runs_equiv = math.ceil(len(escalate) / BATCH)
    return {"decisions": results, "escalated": [e[0]["payee_id"] for e in escalate], "quarantine": quarantine,
            "agent_runs_equivalent": agent_runs_equiv, "seconds": round(time.time() - t0, 1),
            "status": "partial" if any(d["path"] == "api_unavailable" for d in results.values()) else "complete"}
