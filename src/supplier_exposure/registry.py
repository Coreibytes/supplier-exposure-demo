"""GLEIF registry adapter: the 'route first' fast path and an independent answer-key source.
GLEIF level-2 data records who an entity reports as its direct and ultimate parent, or why it
reports none (an 'exception'). Coverage is partial, and reports can lag a deal, so this is
evidence with a date, not the truth."""
from __future__ import annotations

import json
import re
import threading
import time
from pathlib import Path
import urllib.parse
import urllib.request

BASE = "https://api.gleif.org/api/v1"


def _get(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.api+json", "User-Agent": "supplier-exposure-demo"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.loads(r.read())


def _norm(s):
    return re.sub(r"[^a-z0-9 ]", "", s.lower().replace("&", "and"))


def find_entity(name, country="US"):
    q = urllib.parse.urlencode({"filter[fulltext]": name, "page[size]": 15})
    data = _get(f"{BASE}/lei-records?{q}")["data"]
    toks = _norm(name).split()
    best = None
    for r in data:
        e = r["attributes"]["entity"]
        legal = e["legalName"]["name"]
        if r["attributes"]["registration"]["status"] not in ("ISSUED", "LAPSED"):
            continue
        score = (legal and all(t in _norm(legal).split() for t in toks)) * 2 + (e["legalAddress"]["country"] == country)
        score -= len(_norm(legal).split()) * 0.01  # prefer the shortest matching legal name
        if best is None or score > best[0]:
            best = (score, r)
    return best[1] if best and best[0] >= 2 else None


def parent_of(record, level="ultimate-parent"):
    rel = record["relationships"].get(level, {}).get("links", {})
    reg = record["attributes"]["registration"]
    out = {"level": level, "lei": record["id"], "entity": record["attributes"]["entity"]["legalName"]["name"],
           "status": reg["status"], "last_update": (reg.get("lastUpdateDate") or "")[:10],
           "next_renewal": (reg.get("nextRenewalDate") or "")[:10]}
    if "lei-record" in rel:
        p = _get(rel["lei-record"])["data"]
        out.update(parent=p["attributes"]["entity"]["legalName"]["name"], parent_lei=p["id"])
    elif "reporting-exception" in rel:
        ex = _get(rel["reporting-exception"])["data"]["attributes"]
        out.update(parent=None, exception=ex.get("reason"))
    else:
        out.update(parent=None, exception="no_relationship_record")
    return out


CACHE = Path("runs/registry_cache.json")


def direct_parent_name(record):
    rel = record["relationships"].get("direct-parent", {}).get("links", {})
    if "lei-record" in rel:
        return _get(rel["lei-record"])["data"]["attributes"]["entity"]["legalName"]["name"]
    return None


_LOCK = threading.Lock()


def lookup(name, replay=False, max_age_s=None):
    """Cached on disk so a run can be replayed without network access."""
    with _LOCK:
        cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    entry = cache.get(name)
    if entry and ("direct_parent" in entry or not entry.get("entity")):
        # Legacy snapshots only have a date. Treat them as stale when a TTL is requested.
        if replay or max_age_s is None or time.time() - entry.get("looked_up_at", 0) < max_age_s:
            return entry
    if replay:
        raise FileNotFoundError(f"replay mode and no cached registry lookup for {name}")
    rec = find_entity(name)
    out = {"entity": None, "parent": None, "exception": "no_lei_found"} if not rec else parent_of(rec)
    if rec:
        out["direct_parent"] = direct_parent_name(rec)
    out["looked_up"] = time.strftime("%Y-%m-%d")
    out["looked_up_at"] = time.time()
    with _LOCK:
        cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
        cache[name] = out
        CACHE.parent.mkdir(exist_ok=True)
        CACHE.write_text(json.dumps(cache, indent=1, sort_keys=True))
    return out


# Reporting exceptions that, as reported, mean "no corporate parent" (a controlled-by-persons or
# non-consolidating entity). NO_LEI and NON_PUBLIC mean a parent may exist but is not disclosed.
NO_PARENT_REASONS = {"NON_CONSOLIDATING", "NO_KNOWN_PERSON", "NATURAL_PERSONS"}
