"""Score the four policies. --replay checks saved results without changing any run files."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import NamedTemporaryFile
import time

sys.dont_write_bytecode = True
from supplier_exposure import bench, fullrun
from supplier_exposure.cli import load_env
from supplier_exposure.client import Budget, Nimble
from supplier_exposure.ledger import Ledger

RUNS = Path("runs")
DECISION_FIELDS = ("parent", "grade", "path", "needs_review", "review_reason", "roles",
                   "flags", "evidence", "registry", "web")
RUN_METADATA = {"date", "code_sha", "usage", "billed", "recomputed_from_cache"}


def write_json(path, value):
    # Replace only after serialization succeeds. Never leave a truncated cache.
    content = json.dumps(value, indent=1)
    with NamedTemporaryFile("w", dir=path.parent, delete=False, encoding="utf-8") as f:
        f.write(content)
    Path(f.name).replace(path)


def check_replay(saved, result):
    # Compare every decision, citation, escalation, per-vendor outcome and key digest.
    # The machine, recording date and actual usage depend on cache state.
    changed = [k for k in sorted((saved.keys() | result.keys()) - RUN_METADATA)
               if k not in saved or k not in result or saved[k] != result[k]]
    if changed:
        raise ValueError(f"Replay mismatch for {result['split']} {result['evidence_policy']}: "
                         + ", ".join(changed))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=["pilot", "dev", "holdout"])
    parser.add_argument("policy", nargs="?", choices=["standard", "primary_required"], default="standard")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--replay", action="store_true", help="Check recorded outputs offline, without writes")
    mode.add_argument("--rebuild-from-cache", action="store_true",
                      help="Recompute the selected benchmark JSON offline from recorded inputs")
    args = parser.parse_args()
    offline = args.replay or args.rebuild_from_cache
    split, policy = args.split, args.policy
    suffix = "" if policy == "standard" else "_" + policy
    out = RUNS / f"bench_{split}{suffix}.json"
    if not offline:
        load_env()
    if split == "pilot":
        vendors, key, _ = bench.load_pilot(".")
        digest = hashlib.sha256(Path("data/pilot/answer_key.json").read_bytes()).hexdigest()
    else:
        all_vendors, key = bench.load_vendors(".")
        vendors = [v for v in all_vendors if v["split"] == split]
        digest = bench.key_sha(".")
        locked = Path("data/benchmark/answer_key.sha256").read_text().split()[0]
        if digest != locked:
            raise ValueError("Benchmark answer key has changed since it was locked")

    log_path = RUNS / "agent_log_bench.json"
    existing = json.loads(log_path.read_text()) if log_path.exists() else {}
    log = {**json.loads((RUNS / "agent_log_full.json").read_text()), **existing}
    limit = 8 if split == "holdout" and policy == "standard" and not offline else 0
    client = Nimble(budget=Budget(agent_runs=limit, api_calls=0 if offline else 400), replay=offline)
    ledger = Ledger(":memory:" if offline else str(RUNS / f"ledger_{split}{suffix}.db"))
    try:
        run = bench.run_policies(client, vendors, fullrun.aliases("."), ledger, log,
                                 replay_registry=offline, evidence_policy=policy)
    finally:
        ledger.db.close()
    if not offline and policy == "standard":
        write_json(log_path, {**existing, **run["agent_rows"]})

    result = {
        "schema_version": bench.SCHEMA_VERSION, "split": split, "evidence_policy": policy,
        "n": len(vendors), "key_sha256": digest,
        "policies": {}, "decisions": {
            pid: {field: decision.get(field) for field in DECISION_FIELDS}
            for pid, decision in run["decisions"].items()
        },
        "esc_c": run["esc_c"], "esc_d": run["esc_d"],
    }
    for p in "ABCD":
        scores = bench.score(vendors, key, run[p], run["decisions"] if p == "D" else None)
        scores["exposure_error_usd"] = bench.exposure_error(vendors, key, run[p])[0]
        result["policies"][p] = scores
        print(p, {k: v for k, v in scores.items() if k != "per"})
    print("esc C", len(run["esc_c"]), "esc D", len(run["esc_d"]), "billed", client.budget.billed)

    if args.replay:
        check_replay(json.loads(out.read_text()), result)
        print("replay reproduces committed results for", split, policy)
        return

    # Date describes the recorded fixture, not the time of an offline rescore.
    date = time.strftime("%Y-%m-%d")
    if args.rebuild_from_cache:
        date = json.loads(out.read_text()).get("date") if out.exists() else None
    sha = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    write_json(out, {**result, "date": date, "recomputed_from_cache": args.rebuild_from_cache,
                     "code_sha": sha, "billed": client.budget.billed, "usage": client.usage.to_dict()})


if __name__ == "__main__":
    main()
