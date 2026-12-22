"""Combine registry, web search and (when needed) the research agent into one decision with a
grade, the evidence behind it, and a plain reason when a person has to look."""
from __future__ import annotations

from . import evidence, extract, registry


def canon(name, aliases):
    k = extract.key(name or "")
    for c, names in aliases.items():
        if any(k == extract.key(n) for n in names):
            return c
    return k


def registry_view(rec):
    """What GLEIF says, reduced to one of: parent / no_parent / silent."""
    if not rec or not rec.get("entity"):
        return {"kind": "silent", "why": "no LEI found"}
    base = {"entity": rec.get("entity"), "lei": rec.get("lei"), "direct_parent": rec.get("direct_parent")}
    if rec.get("parent"):
        return {"kind": "parent", "parent": rec["parent"], "as_of": rec.get("last_update"), "status": rec.get("status"), **base}
    if rec.get("exception") in registry.NO_PARENT_REASONS:
        return {"kind": "no_parent", "reason": rec["exception"], "as_of": rec.get("last_update"), "status": rec.get("status"), **base}
    return {"kind": "silent", "why": rec.get("exception") or "no relationship record", **base}


SPONSORS = {"silverlake", "turn", "blackstone", "vista", "thoma", "silver", "permira", "hellman", "clearlake", "insight", "kkr", "carlyle",
            "apollo", "tpg", "bain", "advent", "warburg", "francisco", "stg", "ta", "genstar", "veritas"}


def roles(payee, d, reg):
    """Ownership is not one field. Keep the roles apart so each can be wrong, or unknown, separately."""
    parent = None if d.get("needs_review") else d.get("parent")
    independent = d.get("agent_relationship") == "independent" or d.get("renamed_to") or (
        parent == extract.key(payee["payee_name"]) and len(payee["payee_name"].split()) == 1)
    return {
        "commercial_name": payee["payee_name"],
        "registry_candidate": reg.get("entity"), "candidate_lei": reg.get("lei"),
        "direct_parent": reg.get("direct_parent"),
        "ultimate_accounting_parent": reg.get("parent") if parent and not independent else None,
        "sponsor": parent if not independent and parent in SPONSORS else None,
        "status": "unresolved" if not parent else ("independent" if independent else "resolved"),
        "independence_note": ("registry reports no parent; that is not proof of independence"
                              if reg.get("kind") == "no_parent" else (f"renamed: now {d['renamed_to']}" if d.get("renamed_to") else None)),
    }


# Added after the blind holdout (see docs/adjudication.md): a vendor name made of an ordinary word plus a
# generic business descriptor ("Pinnacle Solutions LLC") matches many unrelated companies. Without a tax ID,
# domain or address on the payee record, only a registry parent record can settle which one is meant.
DESCRIPTORS = {"solutions", "technology", "technologies", "group", "services", "analytics", "software",
               "partners", "systems", "consulting", "enterprises", "holdings"}


def identity_ambiguous(payee_name, reg):
    toks = [t for t in extract.re.findall(r"[a-z0-9]+", payee_name.lower()) if t not in {"inc", "llc", "ltd", "corp", "co", "the"}]
    return len(toks) <= 3 and any(t in DESCRIPTORS for t in toks) and reg.get("kind") != "parent"


def owner_group(token):
    # Display aliases shared across policies, independent of any vendor verdict.
    return {"international": "ibm", "google": "alphabet", "facebook": "meta",
            "hewlett": "hpe", "silver": "silverlake"}.get(token, token)


def route(payee_name, reg, web, evidence_policy="standard"):
    """Decide whether cheap evidence is enough or the agent is needed.
    Returns (accept: bool, path: str, parent_key: str|None)."""
    pk = extract.key(payee_name)
    wk = web["top"] if web and web.get("top") else None
    web_ok = bool(web) and web.get("sufficient", False)
    if reg["kind"] == "parent":
        rk = extract.key(reg["parent"])
        if wk and owner_group(wk) != owner_group(rk) and (web_ok or web.get("top_domains", 0) >= 2):
            return False, "conflict:registry_vs_web", None
        return True, "registry+web" if wk == rk else "registry", rk
    if reg["kind"] == "no_parent":
        # A registry exception ("no known person", "natural persons") is silence, not proof: private-equity
        # owned companies report exactly that. Independence has to be shown by something positive.
        return False, ("conflict:registry_says_independent_web_names_parent" if web_ok else "registry_exception_not_proof"), None
    # registry silent
    if web_ok and identity_ambiguous(payee_name, reg):
        return False, "ambiguous_identity_needs_second_channel", None
    if web_ok and evidence_policy == "standard":
        return True, "web_two_domains", wk
    if web_ok:  # primary_required: two secondary web sources are not enough
        return False, "secondary_evidence_only", None
    return False, "thin_evidence", None


def finalize(payee, aliases, reg, web, path, parent_key, agent_row=None, verification=None, evidence_policy="standard"):
    """Build the decision record and its grade."""
    d = {"payee": payee["payee_name"], "path": path, "registry": reg, "web": {k: web.get(k) for k in ("top", "top_domains", "urls")} if web else None}
    d["evidence"] = []
    if agent_row is not None:
        rel = agent_row.get("relationship")
        pname = agent_row.get("ultimate_parent")
        parent = extract.key(pname) if pname and rel != "cannot_verify" else None
        d.update(parent=canon(pname, aliases) if parent else None, parent_name=pname, since=agent_row.get("ownership_since_year"),
                 agent_relationship=rel)
        v = verification or {}
        d["evidence"].append({"type": "agent_citation", **v})
        ok = v.get("status") == "verified" and v.get("quote") and v.get("url")
        if parent and ok:
            d["grade"] = "verified"
        elif parent and reg["kind"] == "parent" and extract.key(reg["parent"]) == parent:
            d["grade"] = "corroborated"
        elif parent and rel == "independent" and reg["kind"] == "no_parent" and v.get("status") == "listed":
            d["grade"] = "independent_listed"
        elif parent and rel == "independent" and reg["kind"] == "no_parent":
            d["grade"] = "independent_as_reported"
        elif parent:
            d["grade"] = "cited"
        else:
            d["grade"] = "unproven"
        # a conflict between a verified web answer and the registry is a registry-lag signal worth a human glance
        if reg["kind"] == "parent" and parent and extract.key(reg["parent"]) != parent:
            d["flags"] = ["registry_disagrees"]
        elif reg["kind"] == "no_parent" and parent and parent != extract.key(payee["payee_name"]) and rel != "independent":
            d["flags"] = ["registry_lags_deal"]
        d["escalated"] = True
    else:
        d.update(parent=canon(parent_key, aliases) if parent_key else None, escalated=False)
        if path in ("registry+web", "registry"):
            d["grade"] = "registry"
        elif path == "web_two_domains":
            d["grade"] = "corroborated"
        else:
            d["grade"] = "unproven"
    if reg["kind"] != "silent":
        d["evidence"].append({"type": "registry", "as_of": reg.get("as_of"), "status": reg.get("status"),
                              "says": reg.get("parent") or f"no parent ({reg.get('reason')})"})
    if web and web.get("urls"):
        d["evidence"].append({"type": "web_search", "urls": web["urls"][:2], "independent_domains": web.get("top_domains")})
    renamed = (web or {}).get("renamed_to") or []
    if d.get("parent") in renamed and d.get("grade") != "unproven":  # the "parent" is the vendor's own new name
        d.update(parent=extract.key(payee["payee_name"]), renamed_to=d["parent"], grade="rename_signal")
    # a generic name matches many companies; accept an answer only when two channels (web search and agent) agree
    if identity_ambiguous(payee["payee_name"], reg) and d.get("parent") and d.get("parent") != (web or {}).get("top"):
        d.update(grade="unproven", ambiguous_identity=True, parent_claimed=d["parent"], parent=None)
    # who needs to look
    reason = None
    if d.get("ambiguous_identity"):
        reason = "ambiguous identity: generic name, no tax ID/domain/address on the record, and web search and agent do not agree"
    elif d["grade"] in ("cited", "unproven"):
        reason = f"grade {d['grade']}: evidence does not prove the relationship"
    elif "registry_disagrees" in d.get("flags", []):
        reason = "registry and a verified source name different parents"
    elif reg.get("kind") == "parent" and reg.get("status") not in (None, "ISSUED"):
        reason = "registry record is not current"
    elif evidence_policy == "primary_required" and d["grade"] not in ("registry", "verified"):
        reason = "requires a registry parent or a checked relationship quote"
    d["needs_review"] = bool(reason)
    d["roles"] = roles(payee, d, reg)
    d["review_reason"] = reason
    return d
