"""Score predictions against the answer key and compute exposure."""
from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path

from . import extract

PRICES = {  # USD, from Nimble's public pricing page (checked 2026-12-21)
    "search_lite_per_call": 1.10 / 1000, "search_standard_per_call": 5.00 / 1000,
    "agent_high_per_run": 0.50, "agent_medium_per_run": 0.10,
}


def load(data_dir="data/pilot"):
    d = Path(data_dir)
    payees = list(csv.DictReader(open(d / "ledger.csv")))
    for p in payees:
        p["annual_spend_usd"] = int(p["annual_spend_usd"])
    key = json.load(open(d / "answer_key.json"))
    return payees, key


def canonical(k, aliases):
    for canon, names in aliases.items():
        if k and any(k == extract.key(n) for n in names):
            return canon
    return k


def dollars(usage):
    c = usage["search_calls"].get("lite", 0) * PRICES["search_lite_per_call"]
    c += usage["search_calls"].get("standard", 0) * PRICES["search_standard_per_call"]
    c += usage["agent_runs"].get("high", 0) * PRICES["agent_high_per_run"]
    c += usage["agent_runs"].get("medium", 0) * PRICES["agent_medium_per_run"]
    return round(c, 4)


def score(payees, key, result, usage=None):
    aliases, truth = key["aliases"], key["payees"]
    per, correct, wrong, missed, review = {}, 0, 0, 0, 0
    groups = defaultdict(int)
    for p in payees:
        pid = p["payee_id"]
        pred = result["predictions"].get(pid, {})
        pk = pred.get("parent") if pred.get("claimed") else None
        canon = canonical(pk, aliases) if pk else "own:" + pid
        want = truth[pid]["parent"]
        if canon == want:
            verdict = "correct"
            correct += 1
        elif not pk:
            verdict = "missed"
            missed += 1
        else:
            verdict = "incorrect"
            wrong += 1
        review += bool(pred.get("needs_review"))
        groups[canon] += p["annual_spend_usd"]
        per[pid] = {"payee": p["payee_name"], "predicted": canon, "truth": want, "verdict": verdict,
                    "source": pred.get("source"), "needs_review": bool(pred.get("needs_review")),
                    "urls": pred.get("urls", [])[:2]}
    total = sum(p["annual_spend_usd"] for p in payees)
    top = max(groups, key=groups.get)
    out = {"correct": correct, "incorrect": wrong, "missed": missed, "n": len(payees),
           "accuracy": round(correct / len(payees), 3), "human_review": review,
           "groups": len(groups), "top_group": top, "top_group_share": round(groups[top] / total, 4),
           "group_spend": dict(sorted(groups.items(), key=lambda kv: -kv[1])), "per_payee": per,
           "seconds": result.get("seconds")}
    if usage:
        out["usage"] = usage
        out["cost_usd"] = dollars(usage)
        out["cost_per_correct_usd"] = round(out["cost_usd"] / correct, 4) if correct else None
    return out


def truth_groups(payees, key):
    g = defaultdict(int)
    for p in payees:
        g[key["payees"][p["payee_id"]]["parent"]] += p["annual_spend_usd"]
    total = sum(g.values())
    return {k: {"spend": v, "share": round(v / total, 4)} for k, v in sorted(g.items(), key=lambda kv: -kv[1])}
