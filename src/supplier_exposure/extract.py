"""Turn search snippets into ownership findings. Deliberately plain: regexes over the
title and description Nimble returns, then a vote across independent domains."""
from __future__ import annotations

import re
from collections import defaultdict
from urllib.parse import urlparse

NAME = r"([A-Z][A-Za-z0-9&.\-]*(?:\s+(?:[A-Z][A-Za-z0-9&.\-]*|of|and|&)){0,3})"
PATTERNS = [
    rf"subsidiary of {NAME}",
    rf"(?:acquired|bought|purchased) by {NAME}",
    rf"owned by {NAME}",
    rf"(?:division|unit|business|brand|company|arm) (?:of|within) {NAME}",
    rf"parent company(?: is|,| of)? {NAME}",
    rf"part of (?:the )?{NAME}",
]
SUFFIX = {"inc", "corp", "corporation", "llc", "ltd", "co", "company", "group", "plc", "the",
          "investor", "investors", "investment", "funds", "fund", "consortium", "led", "by", "managed"}
def renames(text: str, payee: str):
    """Names the payee is now called: 'Block, Inc. (formerly Square, Inc.)', 'Square was renamed Block'.
    A rename is the same company under a new name, not a parent."""
    first = re.escape(payee.split()[0].rstrip(".,"))
    pats = [rf"{NAME}\s*\((?:formerly|previously|originally)(?: known as)?\s+{first}",
            rf"{NAME}[^.]{{0,40}}formerly(?: known as)?\s+{first}",
            rf"{first}[^.]{{0,30}}(?:was )?(?:renamed|rebranded as|changed its name to)\s+{NAME}"]
    return [m.group(1) for pat in pats for m in re.finditer(pat, text)]


STOP = {"The", "A", "An", "It", "In", "On", "As", "This", "That", "Its", "Their", "Who", "What"}


def domain(url: str) -> str:
    host = urlparse(url).netloc.lower().removeprefix("www.")
    parts = host.split(".")
    return ".".join(parts[-2:]) if len(parts) >= 2 else host


def key(name: str) -> str:
    """First meaningful token of a company name: 'Amazon.com, Inc.' -> 'amazon'."""
    s = re.sub(r"\.com\b", "", name.lower())
    toks = [t for t in re.findall(r"[a-z0-9]+", s) if t not in SUFFIX]
    return toks[0] if toks else ""


def candidates(text: str, payee: str):
    """Yield raw parent names claimed in one snippet."""
    self_key = key(payee)
    found = []
    for pat in PATTERNS:
        for m in re.finditer(pat, text):
            found.append(m.group(1))
    # "X acquired <payee>" order
    first = re.escape(payee.split()[0].rstrip(".,"))
    for m in re.finditer(rf"{NAME} (?:acquired|bought|completed (?:its|the) acquisition of|closed (?:its|the) acquisition of) {first}", text):
        found.append(m.group(1))
    for raw in found:
        words = [w for w in raw.split() if w not in STOP]
        raw = " ".join(words).strip(" .,-")
        k = key(raw)
        if k and k != self_key and len(k) > 2:
            yield raw


def findings(payee: str, results: list[dict]) -> dict:
    """Vote across results. Returns top parent key, supporting domains and rivals."""
    votes: dict[str, dict] = defaultdict(lambda: {"domains": set(), "raw": defaultdict(int), "urls": []})
    renamed = set()
    for r in results:
        text = f"{r.get('title', '')}. {r.get('description', '')}"
        renamed |= {key(x) for x in renames(text, payee) if key(x) and key(x) != key(payee)}
    for r in results:
        text = f"{r.get('title', '')}. {r.get('description', '')}"
        for raw in sorted(set(candidates(text, payee))):
            if key(raw) in renamed:
                continue
            v = votes[key(raw)]
            v["domains"].add(domain(r["url"]))
            v["raw"][raw] += 1
            if r["url"] not in v["urls"]:
                v["urls"].append(r["url"])
    ranked = sorted(votes.items(), key=lambda kv: (-len(kv[1]["domains"]), -sum(kv[1]["raw"].values())))
    out = {"top": None, "top_domains": 0, "rivals": {}, "urls": [], "renamed_to": sorted(renamed)}
    if ranked:
        k, v = ranked[0]
        out.update(top=k, top_name=max(v["raw"], key=v["raw"].get), top_domains=len(v["domains"]),
                   urls=v["urls"][:3])
        out["rivals"] = {rk: len(rv["domains"]) for rk, rv in ranked[1:4]}
    return out


def sufficient(f: dict, min_domains: int = 2) -> bool:
    """Is the evidence good enough to stop? Two independent domains agree and nothing contradicts them.
    Any rival parent, even from one page, means a newer or different owner may exist: escalate."""
    if not f["top"] or f["top_domains"] < min_domains:
        return False
    return not f["rivals"]
