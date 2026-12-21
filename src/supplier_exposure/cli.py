"""python -m supplier_exposure run [--only A|B|C] [--replay]"""
from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path

from . import evaluate, strategies
from .client import Nimble

RESULTS = Path("runs/results.json")


def load_env():
    env = Path(".env")
    if env.exists():
        for line in env.read_text().splitlines():
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def snap(client):
    return copy.deepcopy(client.usage.to_dict())


def delta(after, before):
    return {"search_calls": {k: after["search_calls"][k] - before["search_calls"][k] for k in after["search_calls"]},
            "agent_runs": {k: v - before["agent_runs"].get(k, 0) for k, v in after["agent_runs"].items()},
            "cache_hits": after["cache_hits"] - before["cache_hits"]}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="supplier_exposure")
    ap.add_argument("cmd", choices=["run", "report"])
    ap.add_argument("--only", choices=["A", "B", "C"], action="append")
    ap.add_argument("--replay", action="store_true", help="use only cached API responses; no key needed")
    args = ap.parse_args(argv)
    load_env()
    if args.cmd == "report":
        from . import report
        report.build()
        return
    payees, key = evaluate.load()
    client = Nimble(replay=args.replay)
    only = set(args.only or "ABC")
    results = json.loads(RESULTS.read_text()) if RESULTS.exists() else {}
    results["truth_groups"] = evaluate.truth_groups(payees, key)
    results["total_spend"] = sum(p["annual_spend_usd"] for p in payees)

    def record(name, label, res, before):
        sc = evaluate.score(payees, key, res, delta(snap(client), before))
        sc["label"] = label
        if "escalated" in res:
            sc["escalated"] = res["escalated"]
        results[name] = sc
        print(f"{name} {label}: {sc['correct']}/{sc['n']} correct, {sc['incorrect']} wrong, {sc['missed']} missed, "
              f"review={sc['human_review']}, top group {sc['top_group']} {sc['top_group_share']:.1%}, "
              f"cost ${sc.get('cost_usd')}, {sc['seconds']}s")

    a_res = None
    b = snap(client)
    a_res = strategies.basic_search(client, payees)
    if "A" in only:
        record("A", "Basic search", a_res, b)
    if "B" in only:
        b = snap(client)
        res = strategies.agent_for_everything(client, payees)
        record("B", "Agent for everything", res, b)
    if "C" in only:
        b = snap(client)
        s2 = strategies.basic_search(client, payees)  # same cached calls, counted in C's cost
        res = strategies.selective(client, payees, s2)
        record("C", "Selective verification", res, b)
    RESULTS.parent.mkdir(exist_ok=True)
    RESULTS.write_text(json.dumps(results, indent=1))
