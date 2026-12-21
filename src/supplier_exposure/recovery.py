"""Guards around agent output and run-to-run drift: schema validation, duplicate quarantine,
and a regression comparison between two runs of the same benchmark."""
from __future__ import annotations

REQUIRED = {"payee_id": str, "payee_name": str, "relationship": str}
RELATIONSHIPS = {"independent", "subsidiary_or_division", "cannot_verify"}


def validate_row(row):
    """Return a list of problems with one agent row (empty list = valid)."""
    if not isinstance(row, dict):
        return ["row is not an object"]
    bad = [f"missing or wrong type: {k}" for k, t in REQUIRED.items() if not isinstance(row.get(k), t) or not row.get(k)]
    if row.get("relationship") not in RELATIONSHIPS:
        bad.append(f"relationship {row.get('relationship')!r} not in schema")
    elif row["relationship"] != "cannot_verify" and not row.get("ultimate_parent"):
        bad.append("relationship claims an answer but ultimate_parent is empty")
    return bad


def validate_rows(rows, expected_ids):
    """Split agent output into rows safe to use and rows held back.
    Held back: schema violations, vendors we did not ask about, and duplicates. An identical
    duplicate is dropped; conflicting duplicates are both quarantined for a person."""
    clean, quarantined, seen = {}, [], {}
    for row in rows:
        problems = validate_row(row)
        pid = row.get("payee_id") if isinstance(row, dict) else None
        if problems:
            quarantined.append({"row": row, "why": "; ".join(problems)})
        elif pid not in expected_ids:
            quarantined.append({"row": row, "why": "vendor was not in the request"})
        elif pid in seen:
            if (seen[pid].get("ultimate_parent"), seen[pid].get("relationship")) == (row.get("ultimate_parent"), row.get("relationship")):
                continue  # harmless repeat
            clean.pop(pid, None)
            quarantined.append({"row": row, "why": "conflicting duplicate response"})
            quarantined.append({"row": seen[pid], "why": "conflicting duplicate response"})
        else:
            seen[pid] = row
            clean[pid] = row
    return clean, quarantined


def compare_runs(baseline, current):
    """Regression check between two {vendor: decision} maps from the same benchmark.
    Any changed parent or lowered grade is an alert; it does not decide which run is right."""
    order = {"unproven": 0, "cited": 1, "independent_as_reported": 2, "registry": 3, "corroborated": 3,
             "independent_listed": 4, "verified": 4}
    alerts = []
    for pid, old in baseline.items():
        new = current.get(pid)
        if new is None:
            alerts.append({"vendor": pid, "kind": "missing_in_current"})
        elif old.get("parent") != new.get("parent"):
            alerts.append({"vendor": pid, "kind": "parent_changed", "was": old.get("parent"), "now": new.get("parent")})
        elif order.get(new.get("grade"), 0) < order.get(old.get("grade"), 0):
            alerts.append({"vendor": pid, "kind": "grade_lowered", "was": old.get("grade"), "now": new.get("grade")})
    return alerts
