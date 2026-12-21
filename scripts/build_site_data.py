"""Assemble site/data.js from the versioned result files. No numbers are typed by hand."""
import csv, json, subprocess
from pathlib import Path
from supplier_exposure import bench, extract, impact

R = Path("runs")
def load(n):
    p = R / n
    return json.loads(p.read_text()) if p.exists() else None

def own(name): return "own:" + extract.key(name)

def group_of(claim, name):
    return claim["parent"] if claim["claim"] == "parent" else own(name)

vs, key, aliases = bench.load_pilot(".")
std, pr = load("bench_pilot.json"), load("bench_pilot_primary_required.json")
pilot = []
for v in vs:
    pid = v["payee_id"]; k = key[pid]
    truth = k["accept"][0] if k["outcome"] == "resolved" else own(v["payee_name"])
    row = {"id": pid, "name": v["payee_name"], "spend": v["annual_spend_usd"], "truth": truth, "g": {}, "verdict": {}}
    for tag, res in (("std", std), ("pr", pr)):
        for p in "ABCD":
            if tag == "pr" and p not in ("C", "D"): continue
            per = res["policies"][p]["per"][pid]
            row["g"][p if tag == "std" else p + "_pr"] = truth if per["verdict"] == "correct" else group_of(per["claim"], v["payee_name"])
            row["verdict"][p if tag == "std" else p + "_pr"] = per["verdict"]
    d = std["decisions"][pid]; dp = pr["decisions"][pid]
    row.update(grade=d["grade"], grade_pr=dp["grade"], path=d["path"], roles=d.get("roles"), review=d["needs_review"], review_pr=dp["needs_review"])
    pilot.append(row)

def summ(res):
    out = {}
    for p in "ABCD":
        x = {k: v for k, v in res["policies"][p].items() if k != "per"}
        if p == "D":
            x["correct_with_primary"] = sum(1 for e in res["policies"][p]["per"].values() if e["verdict"] == "correct" and e["grade"] in bench.PRIMARY_GRADES)
        out[p] = x
    return out


def baselines(vendors, key):
    ab = {v["payee_id"]: {"claim": "abstain", "parent": None} for v in vendors}
    ind = {v["payee_id"]: {"claim": "independent", "parent": None} for v in vendors}
    f = lambda c: {k: v for k, v in bench.score(vendors, key, c).items() if k not in ("per", "primary_spend_share")}
    return {"always_abstain": f(ab), "always_independent": f(ind)}
def per(res): return {p: {pid: x["verdict"] for pid, x in res["policies"][p]["per"].items()} for p in "ABCD"}

splits = {}
for s in ("dev", "holdout"):
    res = load(f"bench_{s}.json"); prr = load(f"bench_{s}_primary_required.json")
    names = {v["payee_id"]: v for v in bench.load_vendors(".")[0]}
    splits[s] = {"n": res["n"], "std": summ(res), "pr": summ(prr) if prr else None, "baselines": baselines([v for v in bench.load_vendors(".")[0] if v["split"] == s], bench.load_vendors(".")[1]), "esc_c": len(res["esc_c"]), "esc_d": len(res["esc_d"]),
                 "esc_d_pr": len(prr["esc_d"]) if prr else None, "key_sha256": res["key_sha256"], "date": res["date"],
                 "vendors": [{"id": pid, "name": names[pid]["payee_name"], "segment": names[pid]["segment"], "spend": names[pid]["annual_spend_usd"],
                              "verdict": per(res)["D"][pid], "verdict_B": per(res)["B"][pid], "grade": res["decisions"][pid]["grade"],
                              "parent": res["decisions"][pid]["parent"], "review": res["decisions"][pid]["needs_review"],
                              "reason": res["decisions"][pid]["review_reason"]} for pid in res["decisions"]]}
blind = load("bench_holdout_blind_v1.json")
splits["holdout_blind_v1"] = {"n": blind["n"], "std": summ(blind), "note": "Frozen before the identity guard was added."}
costs = {}
for tag, res in (("std", std), ("pr", pr)):
    n = len(vs)
    costs[tag] = {"A": impact.cost("A", n), "B": impact.cost("B", n), "C": impact.cost("C", n, len(res["esc_c"])),
                  "D": impact.cost("D", n, len(res["esc_d"])), "esc_C": len(res["esc_c"]), "esc_D": len(res["esc_d"])}
sha = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
data = {"meta": {"schema_version": bench.SCHEMA_VERSION, "code_sha": sha, "key_sha256": bench.key_sha("."), "pilot_total": sum(v["annual_spend_usd"] for v in vs),
                 "prices": impact.PRICES}, "pilot": pilot, "pilot_costs": costs, "splits": splits,
        "scenarios": load("scenarios.json"), "latency": bench.latency_stats("runs/cache")}
Path("site/data.js").write_text("window.DATA = " + json.dumps(data, default=str) + ";\n")
print("ok", len(pilot), list(splits))
