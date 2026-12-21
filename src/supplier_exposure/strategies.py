"""Three ways to answer 'who is the ultimate parent of this payee?'."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from . import extract

SKILL = (
    "You are a procurement analyst establishing the current ultimate parent company of vendors. "
    "Each input row is a vendor name exactly as an accounts-payable clerk typed it, plus a spend "
    "category to disambiguate. Identify the legal vendor in the business-software or services "
    "market that fits the category. The ultimate parent is the top company in the ownership chain "
    "as of today. A closed acquisition counts; an announced but unclosed one does not. If the "
    "vendor has no parent, say independent and return the vendor's own company name. Prefer the "
    "parent's SEC filings, investor-relations or press pages, and the vendor's own site; use "
    "Wikipedia and aggregators only for discovery, never as the citation. Never infer: if no "
    "public source states the relationship, mark it cannot_verify and leave source_url null."
)
GOALS = [
    "Return exactly one row per input row, in input order, echoing payee_id",
    "Every ultimate_parent is backed by a source_url on an official or primary page",
    "Report the year the current parent took ownership when a source states it, else null",
    "Use cannot_verify rather than a guess when ownership is unclear or contradictory",
]
SCHEMA = {
    "type": "array",
    "items": {"type": "object", "required": ["payee_id", "payee_name", "relationship"], "properties": {
        "payee_id": {"type": "string", "description": "The payee_id from the input row, unchanged."},
        "payee_name": {"type": "string", "description": "The payee_name from the input row, unchanged."},
        "ultimate_parent": {"type": ["string", "null"], "description": "Name of the current ultimate parent company; the vendor's own name if independent; null if cannot_verify."},
        "relationship": {"type": "string", "enum": ["independent", "subsidiary_or_division", "cannot_verify"], "description": "independent = no parent company; subsidiary_or_division = owned by the ultimate_parent; cannot_verify = no public source settles it."},
        "ownership_since_year": {"type": ["integer", "null"], "description": "Calendar year the current parent took ownership, from a source. Null if not stated or independent."},
        "source_url": {"type": ["string", "null"], "description": "URL of the official or primary page stating the relationship. Null if none."},
    }},
}
BATCH = 5


def self_result(payee):
    return {"parent": extract.key(payee["payee_name"]), "claimed": False}


def basic_search(client, payees, depth="lite"):
    """A: one search per payee, regex extraction, no escalation."""
    out, evidence, seconds = {}, {}, 0.0
    for p in payees:
        q = f"{p['payee_name']} ultimate parent company who owns"
        res = client.search(q, max_results=8, depth=depth)
        seconds += res.get("_elapsed_s", 0)  # recorded when the call was first made
        f = extract.findings(p["payee_name"], res.get("results", []))
        evidence[p["payee_id"]] = f
        if f["top"]:
            out[p["payee_id"]] = {"parent": f["top"], "parent_name": f.get("top_name"), "claimed": True,
                                  "sufficient": extract.sufficient(f), "source": "search", "urls": f["urls"]}
        else:
            out[p["payee_id"]] = {**self_result(p), "sufficient": False, "source": "search", "urls": []}
    return {"predictions": out, "evidence": evidence, "seconds": round(seconds, 1)}


def _agent_batches(client, rows, tag):
    batches = [rows[i:i + BATCH] for i in range(0, len(rows), BATCH)]

    def one(i_b):
        i, batch = i_b
        res = client.agent_run(
            agent_name="supplier-parent-verifier", input="Establish the current ultimate parent of each vendor in input_data.",
            input_data=[{"payee_id": p["payee_id"], "payee_name": p["payee_name"], "category": p["category"]} for p in batch],
            output_schema=SCHEMA, skill=SKILL, goals=GOALS, effort="high")
        return res

    with ThreadPoolExecutor(max_workers=4) as ex:
        results = list(ex.map(one, enumerate(batches)))
    preds, trust, seconds = {}, [], 0
    for res in results:
        seconds = max(seconds, res.get("_elapsed_s", 0))
        content = res.get("output", {}).get("content") or []
        for row in content:
            pid = row.get("payee_id")
            rel = row.get("relationship")
            parent = row.get("ultimate_parent")
            ok = rel in ("independent", "subsidiary_or_division") and parent
            pr = {"parent": extract.key(parent) if ok else None, "parent_name": parent, "claimed": bool(ok),
                  "relationship": rel, "since": row.get("ownership_since_year"),
                  "urls": [row["source_url"]] if row.get("source_url") else [],
                  "needs_review": rel == "cannot_verify" or not row.get("source_url"), "source": f"agent:{tag}"}
            preds[pid] = pr
        trust.append({"confidence": (res.get("output", {}).get("trust") or {}).get("confidence"),
                      "run_id": res.get("_run_id")})
    return preds, trust, seconds


def agent_for_everything(client, payees):
    """B: every payee goes to a Web Search Agent run (batches of five)."""
    preds, trust, seconds = _agent_batches(client, payees, "all")
    for p in payees:  # rows the agent failed to return are explicit misses, never silent
        preds.setdefault(p["payee_id"], {"parent": None, "claimed": False, "needs_review": True,
                                         "source": "agent:all", "note": "row not returned"})
    return {"predictions": preds, "trust": trust, "seconds": seconds}


def selective(client, payees, search_result, agent_all=None):
    """C: keep search answers that have enough evidence; escalate the rest to the agent.
    Escalated rows are re-run as their own batch unless an identical agent result exists."""
    preds, escalate = {}, []
    for p in payees:
        s = search_result["predictions"][p["payee_id"]]
        if s.get("sufficient"):
            preds[p["payee_id"]] = {**s, "needs_review": False, "source": "search"}
        else:
            escalate.append(p)
    trust, agent_seconds = [], 0
    if escalate:
        agent_preds, trust, agent_seconds = _agent_batches(client, escalate, "escalated")
        for p in escalate:
            preds[p["payee_id"]] = agent_preds.get(p["payee_id"], {"parent": None, "claimed": False,
                                                                  "needs_review": True, "source": "agent:escalated"})
    return {"predictions": preds, "escalated": [p["payee_id"] for p in escalate], "trust": trust,
            "seconds": round(search_result["seconds"] + agent_seconds, 1)}
