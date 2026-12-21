"""Load the ledger and each strategy's ownership answers into SQLite so a BI tool can query them."""
from __future__ import annotations

import csv
import json
import sqlite3
from pathlib import Path


def build(root=".", db="runs/exposure.db"):
    root = Path(root)
    Path(db).unlink(missing_ok=True)
    con = sqlite3.connect(db)
    con.executescript((root / "sql/exposure.sql").read_text())
    con.executemany("INSERT INTO payee VALUES (?,?,?,?)",
                    [(r["payee_id"], r["payee_name"], r["category"], int(r["annual_spend_usd"]))
                     for r in csv.DictReader(open(root / "data/pilot/ledger.csv"))])
    con.executemany("INSERT INTO payment VALUES (?,?,?,?)",
                    [(r["invoice_id"], r["payee_id"], r["paid_on"], float(r["amount_usd"]))
                     for r in csv.DictReader(open(root / "data/pilot/transactions.csv"))])
    results = json.loads((root / "runs/results.json").read_text())
    for k in "ABC":
        for pid, v in results.get(k, {}).get("per_payee", {}).items():
            con.execute("INSERT INTO ownership VALUES (?,?,?,?,?,?)",
                        (k, pid, v["predicted"], v["verdict"], int(v["needs_review"]), (v["urls"] or [None])[0]))
    con.commit()
    return con
