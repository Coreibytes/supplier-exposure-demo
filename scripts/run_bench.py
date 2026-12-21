"""Run the four policies on the benchmark. Usage: python scripts/run_bench.py dev|holdout"""
import json, subprocess, sys, time
from collections import Counter
from pathlib import Path
from supplier_exposure import bench, fullrun
from supplier_exposure.cli import load_env
from supplier_exposure.client import Budget, Nimble
from supplier_exposure.ledger import Ledger

replay = "--replay" in sys.argv
args = [a for a in sys.argv[1:] if a != "--replay"]
split = args[0]
epol = args[1] if len(args) > 1 else "standard"
suffix = "" if epol == "standard" else "_" + epol
load_env()
if split == "pilot":
    vs, key, _al = bench.load_pilot(".")
else:
    vendors, key = bench.load_vendors(".")
    vs = [v for v in vendors if v["split"] == split]
logp = Path("runs/agent_log_bench.json")
log = json.loads(logp.read_text()) if logp.exists() else {}
old = json.load(open("runs/agent_log_full.json"))
for k, v in old.items():
    log.setdefault(k, v)
agent_budget = 0 if split in ("dev", "pilot") or replay or epol != "standard" else 8
client = Nimble(budget=Budget(agent_runs=agent_budget, api_calls=400), replay=replay)
db = Path(f"runs/ledger_{split}{suffix}.db"); db.unlink(missing_ok=True)
led = Ledger(str(db)) if "path" in Ledger.__init__.__code__.co_varnames or True else Ledger()
al = fullrun.aliases(".")
r = bench.run_policies(client, vs, al, led, log, replay_registry=replay, evidence_policy=epol)
if epol == "standard":
    logp.write_text(json.dumps(r["agent_rows"], indent=1))
res = {"schema_version": bench.SCHEMA_VERSION, "split": split, "evidence_policy": epol, "n": len(vs), "key_sha256": bench.key_sha("."),
       "code_sha": subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip(),
       "date": time.strftime("%Y-%m-%d"), "billed": client.budget.billed, "usage": client.usage.to_dict(), "policies": {}, "decisions": {k: {x: d.get(x) for x in ("parent","grade","path","needs_review","review_reason","roles","flags")} for k, d in r["decisions"].items()}, "esc_c": r["esc_c"], "esc_d": r["esc_d"]}
for p in "ABCD":
    s = bench.score(vs, key, r[p], r["decisions"] if p == "D" else None)
    ee = bench.exposure_error(vs, key, r[p])[0]
    s["exposure_error_usd"] = ee
    res["policies"][p] = s
    print(p, {k: s.get(k) for k in ("correct", "false_assignment", "missed", "correct_abstention", "unsupported_claim")}, "exp_err", ee, "primary", s["primary_spend_share"])
print("esc C", len(r["esc_c"]), "esc D", len(r["esc_d"]), "billed", client.budget.billed)
out = Path(f"runs/bench_{split}{suffix}.json")
if replay:  # CI check: results must reproduce the committed file exactly
    old = json.loads(out.read_text())
    for p in "ABCD":
        a = {k: v for k, v in old["policies"][p].items() if k != "per"}; b = {k: v for k, v in res["policies"][p].items() if k != "per"}
        assert a == b, (split, p, a, b)
    print("replay reproduces committed results for", split, epol); sys.exit(0)
out.write_text(json.dumps(res, indent=1, default=str))
