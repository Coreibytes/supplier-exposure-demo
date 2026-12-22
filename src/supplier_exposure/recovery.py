"""Guards around agent output and run-to-run drift: schema validation, duplicate quarantine,
and a regression comparison between two runs of the same benchmark."""
from __future__ import annotations

REQUIRED = {"payee_id": str, "payee_name": str, "relationship": str}
RELATIONSHIPS = {"independent", "subsidiary_or_division", "cannot_verify"}


def validate_row(row):
    """Return a list of problems with one agent row (empty list = valid)."""
    if not isinstance(row, dict):
        return ["row is not an object"]
    bad = [f"missing or wrong type: {k}" for k, t in REQUIRED.items()
           if not isinstance(row.get(k), t) or not row[k].strip()]
    for field, typ in (("ultimate_parent", str), ("source_url", str), ("ownership_since_year", int)):
        if row.get(field) is not None and type(row[field]) is not typ:
            bad.append(f"wrong type: {field}")
    rel = row.get("relationship")
    if not isinstance(rel, str) or rel not in RELATIONSHIPS:
        bad.append(f"relationship {rel!r} not in schema")
    elif rel != "cannot_verify" and not str(row.get("ultimate_parent") or "").strip():
        bad.append("relationship claims an answer but ultimate_parent is empty")
    return bad


def validate_rows(rows, expected_ids):
    """Split agent output into rows safe to use and rows held back.
    Held back: schema violations, vendors we did not ask about, and duplicates. An identical
    duplicate is dropped; conflicting duplicates are both quarantined for a person."""
    if not isinstance(rows, list):
        return {}, [{"row": rows, "why": "agent output is not an array"}]
    clean, quarantined, seen = {}, [], {}
    for row in rows:
        problems = validate_row(row)
        pid = row.get("payee_id") if isinstance(row, dict) else None
        if problems:
            quarantined.append({"row": row, "why": "; ".join(problems)})
        elif pid not in expected_ids:
            quarantined.append({"row": row, "why": "vendor was not in the request"})
        elif isinstance(expected_ids, dict) and expected_ids[pid] != row["payee_name"]:
            quarantined.append({"row": row, "why": "vendor name differs from the request"})
        elif pid in seen:
            if seen[pid] == row:
                continue  # harmless repeat
            if clean.pop(pid, None) is not None:
                quarantined.append({"row": seen[pid], "why": "conflicting duplicate response"})
            quarantined.append({"row": row, "why": "conflicting duplicate response"})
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
