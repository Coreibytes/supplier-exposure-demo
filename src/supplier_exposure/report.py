"""Build the static dashboard (site/index.html + site/data.js) from runs/results.json."""
from __future__ import annotations

import json
from pathlib import Path

from . import evaluate

NAMES = {"amazon": "Amazon", "microsoft": "Microsoft", "salesforce": "Salesforce", "ibm": "IBM",
         "broadcom": "Broadcom", "cisco": "Cisco", "hpe": "Hewlett Packard Enterprise",
         "alphabet": "Alphabet", "twilio": "Twilio", "silverlake": "Silver Lake", "datadog": "Datadog"}


def build(root="."):
    root = Path(root)
    results = json.loads((root / "runs/results.json").read_text())
    payees, key = evaluate.load(root / "data")
    spend = {p["payee_id"]: p["annual_spend_usd"] for p in payees}
    total = results["total_spend"]
    top_payee = max(payees, key=lambda p: p["annual_spend_usd"])
    data = {"total": total, "top_payee": {"name": top_payee["payee_name"], "share": top_payee["annual_spend_usd"] / total},
            "truth": results["truth_groups"], "names": NAMES, "strategies": {}, "payees": []}
    for k in "ABC":
        if k in results:
            r = dict(results[k])
            r.pop("per_payee", None)
            data["strategies"][k] = r
    for p in payees:
        row = {"id": p["payee_id"], "name": p["payee_name"], "category": p["category"], "spend": spend[p["payee_id"]],
               "truth": key["payees"][p["payee_id"]]["parent"], "since": key["payees"][p["payee_id"]]["since"]}
        for k in "ABC":
            if k in results:
                row[k] = results[k]["per_payee"][p["payee_id"]]
        data["payees"].append(row)
    out = root / "site"
    out.mkdir(exist_ok=True)
    (out / "data.js").write_text("window.DATA = " + json.dumps(data, indent=1) + ";\n")
    print("wrote site/data.js")
