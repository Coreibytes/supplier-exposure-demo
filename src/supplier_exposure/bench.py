"""Benchmark: outcome-based scoring and the policies compared on the same vendors.

Outcomes (against a locked key):
  correct            names an accepted parent, or correctly says independent
  false_assignment   names a parent that is not accepted, or says independent when a parent exists
  missed             a parent exists (or the company is independent) and the policy abstained
  correct_abstention the record cannot identify one entity, and the policy said so
  unsupported_claim  the record cannot identify one entity, but the policy claimed an answer
An empty set of predictions therefore scores zero correct (it can only abstain)."""
from __future__ import annotations

import csv
import hashlib
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path

from . import decision, evidence, extract, impact, pipeline

SCHEMA_VERSION = 2
PRIMARY_GRADES = {"verified", "registry", "independent_listed"}


def load_vendors(root="."):
    root = Path(root)
    vendors = []
    for r in csv.DictReader(open(root / "data/benchmark/vendors.csv")):
        vendors.append({"payee_id": r["vendor_id"], "payee_name": r["vendor_name"], "category": r["category"],
                        "annual_spend_usd": int(r["annual_spend_usd"]), "segment": r["segment"], "split": r["split"]})
    key = json.loads((root / "data/benchmark/answer_key.json").read_text())["vendors"]
    return vendors, key


def load_pilot(root="."):
    root = Path(root)
    pilot = json.loads((root / "data/pilot/answer_key.json").read_text())
    vendors, key = [], {}
    for r in csv.DictReader(open(root / "data/pilot/ledger.csv")):
        pid = r["payee_id"]
        vendors.append({"payee_id": pid, "payee_name": r["payee_name"], "category": r["category"],
                        "annual_spend_usd": int(r["annual_spend_usd"]), "segment": "pilot", "split": "pilot"})
        want = pilot["payees"][pid]
        names = pilot["aliases"][want["parent"]]
        key[pid] = ({"outcome": "independent", "accept": []} if want["relationship"] == "independent"
                    else {"outcome": "resolved", "accept": [extract.key(n) for n in names] + [want["parent"]]})
    return vendors, key, pilot["aliases"]


def key_sha(root="."):
    return hashlib.sha256((Path(root) / "data/benchmark/answer_key.json").read_bytes()).hexdigest()


# ---- claims ---------------------------------------------------------------------------------
def claim_from_agent(row):
    if not row:
        return {"claim": "abstain", "parent": None}
    rel, parent = row.get("relationship"), row.get("ultimate_parent")
    if rel == "cannot_verify" or not parent:
        return {"claim": "abstain", "parent": None}
    if rel == "independent":
        return {"claim": "independent", "parent": extract.key(parent)}
    return {"claim": "parent", "parent": extract.key(parent)}


def claim_from_web(f):
    return {"claim": "parent", "parent": f["top"]} if f.get("top") else {"claim": "abstain", "parent": None}


def _tokens(name):
    import re
    s = re.sub(r"\.com\b", "", name.lower())
    return [t for t in re.findall(r"[a-z0-9]+", s) if t not in extract.SUFFIX]


def claim_from_decision(d):
    if d.get("grade") in ("unproven",) or not d.get("parent"):
        return {"claim": "abstain", "parent": None}
    if d.get("parent") == extract.key(d.get("payee", "")) and len(_tokens(d.get("payee", ""))) == 1:
        # a one-word company whose registry "parent" is its own holding entity (Stripe -> Stripe Global Holdings)
        return {"claim": "independent", "parent": d["parent"]}
    if d.get("agent_relationship") == "independent" or d.get("grade", "").startswith("independent"):
        return {"claim": "independent", "parent": d["parent"]}
    return {"claim": "parent", "parent": d["parent"]}


def verdict(c, k):
    outcome = k["outcome"]
    if outcome == "unresolved":
        return "correct_abstention" if c["claim"] == "abstain" else "unsupported_claim"
    if c["claim"] == "abstain":
        return "missed"
    if outcome == "independent":
        return "correct" if c["claim"] == "independent" else "false_assignment"
    if c["claim"] == "independent":
        return "false_assignment"
    return "correct" if _accepted(c["parent"], k["accept"]) else "false_assignment"


def _accepted(parent, accept):
    """Exact match, or the predicted key starts with an accepted token ('paloalto' vs 'palo').
    Added after the key was locked; it never changes the key file."""
    return any(parent == a or (len(a) >= 4 and parent.startswith(a)) for a in accept)


def group_of(vendor, c, k):
    """Which exposure group does the vendor's spend land in under this claim?"""
    if c["claim"] == "parent":
        return c["parent"]
    return "own:" + extract.key(vendor["payee_name"])  # independent or abstained: its own bucket


def truth_group(vendor, k):
    if k["outcome"] == "resolved":
        return k["accept"][0]
    return "own:" + extract.key(vendor["payee_name"])


def score(vendors, key, claims, decisions=None):
    out = defaultdict(int)
    per = {}
    primary_spend = total = 0
    for v in vendors:
        pid = v["payee_id"]
        c = claims.get(pid, {"claim": "abstain", "parent": None})
        r = verdict(c, key[pid])
        out[r] += 1
        total += v["annual_spend_usd"]
        d = (decisions or {}).get(pid) or {}
        if r in ("correct",) and d.get("grade") in PRIMARY_GRADES:
            primary_spend += v["annual_spend_usd"]
        per[pid] = {"vendor": v["payee_name"], "verdict": r, "claim": c, "grade": d.get("grade")}
    n = len(vendors)
    out = dict(out)
    out.update(n=n, per=per, primary_spend_share=round(primary_spend / total, 4))
    return out


def exposure_error(vendors, key, claims):
    t = defaultdict(float)
    p = defaultdict(float)
    for v in vendors:
        c = claims.get(v["payee_id"], {"claim": "abstain", "parent": None})
        t[truth_group(v, key[v["payee_id"]])] += v["annual_spend_usd"]
        k = key[v["payee_id"]]
        # an accepted answer lands in the true group even when it spells the parent differently ('international' for IBM)
        p[truth_group(v, k) if verdict(c, k) == "correct" else group_of(v, c, k)] += v["annual_spend_usd"]
    keys = set(t) | set(p)
    return sum(abs(t.get(k, 0) - p.get(k, 0)) for k in keys) / 2, dict(t), dict(p)


def flagged_sweep(vendors, key, claims, limits):
    total = sum(v["annual_spend_usd"] for v in vendors)
    _, t, p = exposure_error(vendors, key, claims)
    rows = []
    for lim in limits:
        ft = {k for k, s in t.items() if s / total >= lim and not k.startswith("own:") or (k.startswith("own:") and s / total >= lim)}
        fp = {k for k, s in p.items() if s / total >= lim}
        rows.append({"limit": lim, "missed_flags": sorted(ft - fp), "false_flags": sorted(fp - ft)})
    return rows


# ---- policies -------------------------------------------------------------------------------
def run_policies(client, vendors, aliases, ledger, agent_log, replay_registry=False, evidence_policy="standard"):
    webs = {v["payee_id"]: pipeline.web_view(client, v) for v in vendors}
    A = {pid: claim_from_web(w) for pid, w in webs.items()}
    rows = pipeline.agent_rows(client, vendors, agent_log)  # B: agent for everything (fills the log)
    B = {pid: claim_from_agent(rows.get(pid)) for pid in webs}
    C, esc_c = {}, []
    for v in vendors:
        pid = v["payee_id"]
        # the selective rule accepts two agreeing web pages; those are secondary sources, so a
        # primary-source requirement leaves it nothing it may accept without the agent
        if webs[pid]["sufficient"] and evidence_policy == "standard":
            C[pid] = claim_from_web(webs[pid])
        else:
            esc_c.append(pid)
            C[pid] = B[pid]
    prod = pipeline.run(client, vendors, aliases, ledger, agent_log=rows, replay_registry=replay_registry,
                        evidence_policy=evidence_policy)
    D = {pid: claim_from_decision(d) for pid, d in prod["decisions"].items()}
    return {"A": A, "B": B, "C": C, "D": D, "decisions": prod["decisions"], "esc_c": esc_c,
            "esc_d": prod["escalated"], "agent_rows": rows}


def cost(policy, n, esc):
    return impact.cost(policy, n, len(esc))


def latency_stats(cache_dir="runs/cache"):
    out = {}
    for kind in ("search", "agent", "extract"):
        xs = []
        for f in Path(cache_dir).glob(f"{kind}-*.json"):
            try:
                t = json.loads(f.read_text()).get("_elapsed_s")
            except ValueError:
                continue
            if t is not None:
                xs.append(float(t))
        if xs:
            xs.sort()
            out[kind] = {"n": len(xs), "median_s": round(statistics.median(xs), 1),
                         "p95_s": round(xs[min(len(xs) - 1, math.ceil(0.95 * len(xs)) - 1)], 1)}
    return out
