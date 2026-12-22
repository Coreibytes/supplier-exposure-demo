"""Decision-impact analysis: when does deeper research change what the customer does?

The decision: which parent groups exceed the customer's concentration limit, and so get a
renewal review. A policy's answer for a vendor either lands the vendor's spend in the right
group or it does not. We measure that in dollars, and we measure whether the *flagged set*
changes, across a sweep of possible limits (the customer's own policy sets the real one)."""
from __future__ import annotations

import math
from collections import defaultdict

PRICES = {"search_lite": 1.10 / 1000, "extract": 1.00 / 1000, "agent_high": 0.50}


def group_spend(payees, assign):
    g = defaultdict(float)
    for p in payees:
        g[assign[p["payee_id"]]] += p["annual_spend_usd"]
    return g


def flagged(spend, total, limit):
    return {k for k, v in spend.items() if v / total >= limit}


def misallocated(payees, truth, pred):
    """Dollars of spend sitting in the wrong parent group (half the L1 distance of the group vectors)."""
    t, p = group_spend(payees, truth), group_spend(payees, pred)
    keys = set(t) | set(p)
    return sum(abs(t.get(k, 0) - p.get(k, 0)) for k in keys) / 2


def sweep(payees, truth, pred, limits):
    total = sum(p["annual_spend_usd"] for p in payees)
    t, pr = group_spend(payees, truth), group_spend(payees, pred)
    rows = []
    for lim in limits:
        ft, fp = flagged(t, total, lim), flagged(pr, total, lim)
        rows.append({"limit": lim, "truth_flagged": sorted(ft), "pred_flagged": sorted(fp),
                     "missed": sorted(ft - fp), "false": sorted(fp - ft), "flips": len(ft ^ fp)})
    return rows


def cost(policy, n, n_escalated=0):
    c = n * PRICES["search_lite"] if policy != "B" else 0.0
    if policy == "B":
        c += math.ceil(n / 5) * PRICES["agent_high"]
    elif policy in ("C", "D"):
        c += math.ceil(n_escalated / 5) * PRICES["agent_high"]
    if policy == "D":
        c += n_escalated * PRICES["extract"]
    return round(c, 4)


def segments(payees, key_since, truth, search_pred):
    """Where does cheap search go wrong? Split by how recent the ownership change is."""
    seg = defaultdict(lambda: {"n": 0, "wrong": 0, "spend_wrong": 0})
    for p in payees:
        pid = p["payee_id"]
        since = key_since.get(pid)
        s = "independent" if since is None else ("changed 2023 or later" if since >= 2023 else "changed before 2023")
        seg[s]["n"] += 1
        if search_pred[pid] != truth[pid]:
            seg[s]["wrong"] += 1
            seg[s]["spend_wrong"] += p["annual_spend_usd"]
    return dict(seg)
