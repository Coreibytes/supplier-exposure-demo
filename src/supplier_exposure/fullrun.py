"""The 64-vendor evaluation: four policies on the same vendors and the same logged agent answers."""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

from . import decision, evidence, extract, impact, pipeline, strategies
from .ledger import Ledger

EXTRA_ALIASES = {"ibm": ["ibm", "international business machines"], "alphabet": ["alphabet", "google"],
                 "paloalto": ["palo alto networks"], "samsung": ["samsung electronics", "samsung"],
                 "dell": ["dell technologies", "dell"], "hpe": ["hewlett packard enterprise", "hpe"]}
LIMITS = [0.03, 0.05, 0.075, 0.10, 0.15]


def aliases(root="."):
    key = json.loads((Path(root) / "data/pilot/answer_key.json").read_text())
    return {**key["aliases"], **EXTRA_ALIASES}


def load(root="."):
    payees = list(csv.DictReader(open(Path(root) / "data/ledger.csv")))
    for p in payees:
        p["annual_spend_usd"] = int(p["annual_spend_usd"])
    return payees


def policy_A(client, payees, al):
    out, seconds = {}, 0.0
    for p in payees:
        f = pipeline.web_view(client, p)
        out[p["payee_id"]] = decision.canon(f["top"] or p["payee_name"], al) if f["top"] else decision.canon(p["payee_name"], al)
    return out


def run_full(client, ledger, agent_log, root=".", replay=False):
    payees, al = load(root), aliases(root)
    pilot_key = json.loads((Path(root) / "data/pilot/answer_key.json").read_text())["payees"]
    A = policy_A(client, payees, al)
    web = {p["payee_id"]: pipeline.web_view(client, p) for p in payees}
    # D: production pipeline (also gives C's routing, which uses the web rule only)
    prod = pipeline.run(client, payees, al, ledger, agent_log=agent_log, replay_registry=replay)
    D = {pid: d for pid, d in prod["decisions"].items()}
    # C: web-only routing, same logged agent answers
    C, esc_c = {}, []
    for p in payees:
        w = web[p["payee_id"]]
        if w["sufficient"]:
            C[p["payee_id"]] = decision.canon(w["top"], al)
        else:
            esc_c.append(p["payee_id"])
            row = agent_log.get(p["payee_id"])
            C[p["payee_id"]] = decision.canon(row.get("ultimate_parent"), al) if row and row.get("ultimate_parent") and row.get("relationship") != "cannot_verify" else decision.canon(p["payee_name"], al)
    B = {}
    for p in payees:
        row = agent_log.get(p["payee_id"]) or {}
        ok = row.get("ultimate_parent") and row.get("relationship") != "cannot_verify"
        B[p["payee_id"]] = decision.canon(row["ultimate_parent"], al) if ok else decision.canon(p["payee_name"], al)
    Dp = {pid: (d.get("parent") or decision.canon(d["payee"], al)) for pid, d in D.items()}
    return {"payees": payees, "A": A, "B": B, "C": C, "D": Dp, "decisions": D, "esc_c": esc_c,
            "esc_d": prod["escalated"], "pilot_key": pilot_key, "aliases": al, "web": web}
