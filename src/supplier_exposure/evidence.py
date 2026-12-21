"""Evidence grading. The rule: a decision is only 'verified' if I re-opened the cited page
and found a sentence naming both companies and the relationship. Citing is not verifying."""
from __future__ import annotations

import re

from . import extract

CUES = re.compile(r"acqui|subsidiar|wholly|owned|complet|closes|closed|part of|division|merg|parent|business unit|brand of", re.I)
YEAR = re.compile(r"\b(20[0-3]\d)\b")

GRADES = ["verified", "corroborated", "registry", "independent_listed", "independent_as_reported", "cited", "unproven"]
GRADE_TEXT = {
    "verified": "Verified: the cited page was re-opened and a sentence names both companies and the relationship",
    "corroborated": "Corroborated: independent sources agree, not re-opened",
    "registry": "Registry only: GLEIF reports this parent (dated, may lag)",
    "independent_listed": "Independent, listed: a filing shows the company's own shares trade on an exchange",
    "independent_as_reported": "Independent as reported: registry and research agree, no filing proves it (typical for private companies)",
    "cited": "Cited, not confirmed: a source was named but its page did not show the relationship",
    "unproven": "Unproven: no usable evidence",
}
PROVEN = {"verified", "corroborated", "registry", "independent_listed"}
BELIEVED = {"independent_as_reported"}  # accepted and labelled, but not proved
LISTED = re.compile(r"nyse|nasdaq|new york stock exchange|publicly traded|common stock", re.I)


def _sentences(md: str):
    for chunk in re.split(r"(?<=[.!?])\s+|\n+", md):
        chunk = re.sub(r"\s+", " ", re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", chunk)).strip()
        if 25 < len(chunk) < 600:
            yield chunk


def verify(client, url, payee, parent_name):
    """Re-open `url` with Nimble Extract; look for a sentence with payee, parent and a cue."""
    if not url:
        return {"url": None, "status": "no_url", "quote": None, "year": None}
    page = client.extract(url)
    md = (page.get("data") or {}).get("markdown") or ""
    if not md:
        return {"url": url, "status": "unreachable", "quote": None, "year": None}
    pk, ck = extract.key(payee), extract.key(parent_name or "")
    if pk and pk == ck:  # parent's own name is inside the payee's name (e.g. Amazon Web Services)
        hit = next((s for s in _sentences(md) if ck in s.lower()), None)
        return {"url": url, "status": "verified_by_name", "quote": hit, "year": None}
    best = None
    for s in _sentences(md):
        low = s.lower()
        if pk in low and ck in low and CUES.search(s):
            if best is None or (YEAR.search(s) and not YEAR.search(best)) or len(s) < len(best) and YEAR.search(s):
                best = s
    if best:
        y = YEAR.search(best)
        return {"url": url, "status": "verified", "quote": best[:400], "year": int(y.group(1)) if y else None}
    return {"url": url, "status": "no_supporting_quote", "quote": None, "year": None}


def verify_independent(client, url, payee):
    """For an 'independent' claim: re-open the page and look for the company's own listing."""
    if not url:
        return {"url": None, "status": "no_url", "quote": None, "year": None}
    md = (client.extract(url).get("data") or {}).get("markdown") or ""
    if not md:
        return {"url": url, "status": "unreachable", "quote": None, "year": None}
    pk = extract.key(payee)
    for s in _sentences(md):
        if pk in s.lower() and LISTED.search(s) and not re.search(r"subsidiary of|wholly[- ]owned", s, re.I):
            return {"url": url, "status": "listed", "quote": s[:400], "year": None}
    return {"url": url, "status": "no_supporting_quote", "quote": None, "year": None}
