"""Evidence grading. The rule: a decision is only 'verified' if I re-opened the cited page
and found a sentence naming both companies and the relationship. Citing is not verifying."""
from __future__ import annotations

import re

from . import extract

YEAR = re.compile(r"\b(20[0-3]\d)\b")

GRADES = ["verified", "corroborated", "registry", "independent_listed", "independent_as_reported", "rename_signal", "cited", "unproven"]
GRADE_TEXT = {
    "verified": "Verified: the cited page was re-opened and a sentence names both companies and the relationship",
    "corroborated": "Corroborated: signals agree, not re-opened",
    "registry": "Registry only: GLEIF reports this parent (dated, may lag)",
    "independent_listed": "Independent, listed: trading status alone cannot prove independence",
    "independent_as_reported": "Independent as reported: registry and research agree, no filing proves it (typical for private companies)",
    "rename_signal": "A name change points to the same entity. Check its current ownership separately.",
    "cited": "Cited, not confirmed: a source was named but its page did not show the relationship",
    "unproven": "Unproven: no usable evidence",
}
PROVEN = {"verified", "registry"}
BELIEVED = {"independent_as_reported", "independent_listed", "corroborated", "rename_signal"}  # accepted and labelled, but not proved
LISTED = re.compile(r"\b(?:nyse|nasdaq|new york stock exchange|publicly traded)\b", re.I)


def _sentences(md: str):
    for chunk in re.split(r"(?<=[.!?])\s+|\n+", md):
        chunk = re.sub(r"\s+", " ", re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", chunk)).strip()
        if 25 < len(chunk) < 600:
            yield chunk


DISQUALIFY = re.compile(
    r"\b(?:not|no longer|never|rumou?red|plans?|propos\w*|pending|subject to|expected|"
    r"intend\w*|would|could|may acquire|will acquire|will become|would become|set to become|former(?:ly)?|sold|divest\w*|"
    r"terminated|withdrawn|abandoned|denies|if|failed|blocked|agreed to|agreement to|"
    r"seeks?|in talks|previously owned|considering|incorrect|untrue|false|denied|debunked|retracted|reportedly|speculates|speculation)\b|n['’]t\b|[?]", re.I)


def _entity(name):
    # Allow legal suffixes to vary without conflating unrelated first words.
    words = re.findall(r"[a-z0-9]+", name.lower().replace(".com", ""))
    while len(words) > 1 and words[-1] in extract.SUFFIX | {"com"}:
        words.pop()
    return r"\b" + r"[\W_]+".join(map(re.escape, words)) + r"\b"


def verify(client, url, payee, parent_name):
    """Re-open `url` with Nimble Extract; look for a sentence with payee, parent and a cue."""
    if not url:
        return {"url": None, "status": "no_url", "quote": None, "year": None}
    page = client.extract(url)
    md = (page.get("data") or {}).get("markdown") or ""
    if not md:
        return {"url": url, "status": "unreachable", "quote": None, "year": None}
    company, owner = extract.key(payee), extract.key(parent_name or "")
    if not company or not owner or _entity(payee) == _entity(parent_name):
        return {"url": url, "status": "no_supporting_quote", "quote": None, "year": None}
    # Never let a prefix such as "River" stand in for "River Logistics".
    # Capitalized words following a matched target normally extend its name.
    end = r"(?!\s+(?!(?:Inc|LLC|Ltd|Corp|Corporation|Group|PLC|Co|Acquires|Acquired|Completes|Completed|Closes|Closed|Purchases|Buys|Owns|Takes|Is|Was|Has|Announces)\b)(?-i:[A-Z][a-z]+)\b)(?![’']s\b)"
    comp = _entity(payee) + end
    buyer = _entity(parent_name) + end
    # Check the direction as well as both names. A planned transaction, sale or
    # string in a URL is not evidence of a completed acquisition.
    patterns = [
        rf"{buyer}.{{0,145}}?\b(?:acquired|acquires|purchased|purchases|bought|buys|owns|controls|took over)\s+(?:100%\s+of |all (?:of )?(?:the )?(?:outstanding )?(?:shares|stock|equity interests) (?:of|in) )?{comp}",
        rf"{buyer}.{{0,145}}?\b(?:complete[sd]?|completion of|closes|closed|closing of|finali[sz]ed) (?:the |its |their |its previously announced )?(?:acquisition|purchase|takeover) of (?:all (?:the )?(?:outstanding )?shares of )?{comp}",
        rf"{buyer}.{{0,75}}?\b(?:completes?|completed|closes|closed) {comp} (?:acquisition|purchase)",
        rf"{comp}.{{0,55}}?\b(?:subsidiary|division|business unit|part|brand) of {buyer}",
        rf"{comp}.{{0,55}}?\b(?:acquired|owned|purchased|controlled|bought) by {buyer}",
        rf"{buyer}.{{0,45}}?\b(?:acquisition|purchase) of {comp} (?:is complete|has closed|has been completed)",
        rf"{buyer} (?:is |became )(?:the )?(?:ultimate |corporate )?parent (?:company )?of {comp}",
        rf"{comp} (?:lists|names) {buyer} as (?:its |the )?(?:sole|only|100%) (?:owner|shareholder)",
        rf"{buyer} (?:is|became) (?:the )?(?:sole|only|100%) (?:owner|shareholder) of {comp}",
    ]
    transfer = re.compile(rf"(?:owners|founders|shareholders) of {comp} sold all (?:their |the )?shares to {buyer} (?:at|on|upon) closing", re.I)
    links = re.compile("|".join(patterns), re.I)
    hits = []
    for sentence in _sentences(md):
        clean = re.sub(r"\s+", " ", re.sub(r"https?://\S+|[*#_]", "", sentence)).strip()
        if transfer.search(clean) and not DISQUALIFY.search(re.sub(r"\bsold\b", "", clean, flags=re.I)):
            hits.append(clean)
            continue
        if DISQUALIFY.search(clean) or not links.search(clean):
            continue
        hits.append(clean)
    if hits:
        best = min(hits, key=lambda s: (not YEAR.search(s), len(s)))
        y = YEAR.search(best)
        return {"url": url, "status": "verified", "quote": best, "year": int(y.group(1)) if y else None}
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
        if pk and re.search(_entity(payee), s, re.I) and LISTED.search(s) and not DISQUALIFY.search(s) and not re.search(r"subsidiary of|wholly[- ]owned", s, re.I):
            return {"url": url, "status": "listed", "quote": s[:400], "year": None}
    return {"url": url, "status": "no_supporting_quote", "quote": None, "year": None}
