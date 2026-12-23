"""Compact, whitespace-free waypoint names for DCS .miz, HUD, and HMD displays."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Union

if TYPE_CHECKING:
    from game.ato.flightplans.waypointbuilder import StrikeTarget
    from game.theater.theatergroup import TheaterUnit

_LEADING_BRACKET_RE = re.compile(r"^\s*\[[^\]]*\]\s*:?\s*")
_TRAILING_INDEX_RE = re.compile(r"\s*#\d+\s*$")
_NON_ALNUM_RE = re.compile(r"[^A-Za-z0-9]+")
_QUOTED_RE = re.compile(r"'[^']*'")
_WITH_SUFFIX_RE = re.compile(r"\s+\bwith\b.*$", re.IGNORECASE)
_ON_SUFFIX_RE = re.compile(r"\s+\bon\b\s+.*$", re.IGNORECASE)
_BRACKET_TAG_RE = re.compile(r"\[[^\]]*\]")

_NOISE_PHRASES = (
    "insurgent closed emplacement",
    "insurgent open emplacement",
    "closed insurgent",
    "open insurgent",
    "insurgent",
    "emplacement",
    "command post",
)

_CANONICAL_UNIT_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bzsu[-_\s]*23[-_\s]*4\b", re.IGNORECASE), "ZSU23"),
    (re.compile(r"\bzsu[-_\s]*57[-_\s]*2\b", re.IGNORECASE), "ZSU572"),
    (re.compile(r"\bzu[-_\s]*23\b", re.IGNORECASE), "ZU23"),
    (re.compile(r"\bks[-_\s]*19\b", re.IGNORECASE), "KS19"),
    (re.compile(r"\bammunition\s+depot\b", re.IGNORECASE), "AmmoDepot"),
    (re.compile(r"\bfarp\s+tent\b", re.IGNORECASE), "FARPTent"),
    (re.compile(r"\bscud[-_\s]*b\b", re.IGNORECASE), "ScudB"),
)

_LEADING_ROLE_TOKENS = frozenset(
    {"aaa", "sam", "ssm", "mbt", "ifv", "apc", "spg", "mlrs", "ewr", "atgm", "shorad"}
)

_UPPER_COMPONENT_SUFFIXES = frozenset(
    {"sr", "tr", "ln", "pcp", "cp", "ewr", "cwr", "str", "tar", "tfcc", "icp", "tel"}
)


def _camel_compact(text: str, max_len: int, fallback: str) -> str:
    tokens = [tok for tok in _NON_ALNUM_RE.split(text) if tok]
    if not tokens:
        return fallback
    parts: list[str] = []
    for tok in tokens:
        lower = tok.lower()
        if lower in _UPPER_COMPONENT_SUFFIXES:
            parts.append(tok.upper())
        elif tok.isupper() or any(c.isdigit() for c in tok):
            parts.append(tok)
        else:
            parts.append(tok[0].upper() + tok[1:])
    result = "".join(parts)
    result = _NON_ALNUM_RE.sub("", result)[:max_len]
    return result or fallback


def compact_unit_waypoint_name(
    unit_or_name: Union[TheaterUnit, StrikeTarget, str],
    max_len: int = 14,
) -> str:
    """Return a short, whitespace-free unit-type designation (e.g. ``ZU23``)."""
    if isinstance(unit_or_name, str):
        raw = unit_or_name
    else:
        raw = getattr(unit_or_name, "name", "") or ""

    cleaned = _LEADING_BRACKET_RE.sub("", raw)
    cleaned = _TRAILING_INDEX_RE.sub("", cleaned)
    cleaned = _BRACKET_TAG_RE.sub(" ", cleaned)
    cleaned = _QUOTED_RE.sub(" ", cleaned)
    cleaned = _WITH_SUFFIX_RE.sub("", cleaned)
    cleaned = _ON_SUFFIX_RE.sub("", cleaned)

    for pattern, replacement in _CANONICAL_UNIT_PATTERNS:
        if pattern.search(cleaned):
            return replacement[:max_len]

    lower = cleaned.casefold()
    for phrase in _NOISE_PHRASES:
        idx = lower.find(phrase)
        if idx != -1:
            cleaned = cleaned[:idx] + " " + cleaned[idx + len(phrase) :]
            lower = cleaned.casefold()

    words = [w for w in re.split(r"\s+", cleaned.strip()) if w]
    while len(words) > 1 and words[0].casefold() in _LEADING_ROLE_TOKENS:
        words.pop(0)
    while len(words) > 1 and words[-1].casefold() in ("open", "closed", "static"):
        words.pop()

    # Keep short model + optional SAM component suffix (e.g. "Hawk sr" -> "HawkSR").
    if len(words) >= 2 and words[1].casefold() in _UPPER_COMPONENT_SUFFIXES:
        words = words[:2]

    return _camel_compact(" ".join(words), max_len=max_len, fallback="TGT")


def compact_waypoint_name(raw: str, max_len: int = 16) -> str:
    """Return a whitespace-free compact waypoint name suitable for DCS HUD/HMD."""
    cleaned = _BRACKET_TAG_RE.sub(" ", raw)
    cleaned = re.sub(r"\s+\bon\b\s+", " ", cleaned, flags=re.IGNORECASE)
    return _camel_compact(cleaned, max_len=max_len, fallback="WPT")
