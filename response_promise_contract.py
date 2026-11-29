"""Final-answer guard for explicit forward promises in visitor-facing prose.

This is a proportional integrity check, not a word-count or answer-template rule.
It only applies when an answer explicitly announces material that follows.
"""
import re
from typing import Any, Dict, List

_VERSION = "1.0.0"

_COUNT_PATTERN = r"(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten)"
_PROMISE_PATTERNS = (
    ("distinctions", re.compile(r"\b(?:the\s+)?distinctions?\s+(?:below|that\s+follow)\b", re.I)),
    ("distinctions", re.compile(r"\bthe\s+following\s+(?:" + _COUNT_PATTERN + r"\s+)?distinctions?\b", re.I)),
    ("steps", re.compile(r"\bthe\s+following\s+(?:" + _COUNT_PATTERN + r"\s+)?steps?\b", re.I)),
    ("questions", re.compile(r"\bthe\s+following\s+(?:" + _COUNT_PATTERN + r"\s+)?questions?\b", re.I)),
    ("criteria", re.compile(r"\bthe\s+following\s+(?:" + _COUNT_PATTERN + r"\s+)?criteria\b", re.I)),
    ("points", re.compile(r"\bthe\s+following\s+(?:" + _COUNT_PATTERN + r"\s+)?points?\b", re.I)),
    ("categories", re.compile(r"\b(?:fall|fit|group|organize|divide|break)\s+into\s+(?:the\s+)?(?:four|three|two|one|\d+)\s+main(?:\s+(?:categories|areas|groups|parts|forms|layers|types|dimensions))?\b", re.I)),
    ("comparison", re.compile(r"\bwhat\s+follows\s+(?:is|are|will\s+be)\s+(?:a|the)\s+(?:way|method|framework|approach)\s+to\s+compare\b|\bwhat\s+follows\s+(?:is|are|will\s+be)\s+(?:a|the)\s+comparison\b|\b(?:i|we)\s+(?:will|['’]ll)\s+compare\b|\bthe\s+comparison\s+below\b", re.I)),
    ("comparison", re.compile(r"\bthe\s+following\s+(?:" + _COUNT_PATTERN + r"\s+)?comparisons?\b", re.I)),
    ("framework", re.compile(r"\bwhat\s+follows\s+(?:is|are|will\s+be)(?!\s+(?:a|the)\s+(?:comparison\b|(?:way|method|framework|approach)\s+to\s+compare\b))|\bhere\s+(?:is|are)\s+(?:a|the|\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s+(?:way|framework|process|method|approach)\b", re.I)),
    ("framework", re.compile(r"\b(?:below|next)\s+(?:i|we)\s+(?:will\s+)?(?:explain|outline|show|walk\s+through|set\s+out)\b", re.I)),
)

_META_ONLY = re.compile(
    r"\b(?:not\s+(?:archive\s+)?doctrine|the\s+archive\s+(?:does\s+not|is\s+silent|is\s+relevant)|"
    r"i\s+(?:flag|note)\s+that\s+explicitly|source\s+(?:limit|boundary)|"
    r"this\s+is\s+(?:general|ordinary)\s+reasoning|the\s+following\s+is\s+general)\b",
    re.I,
)
_BULLET = re.compile(r"(?m)^\s*(?:[-*•]|\d+[.)])\s+(.+)$")
_COMPARISON_RELATION = re.compile(
    r"\b(?:whereas|while|by\s+contrast|in\s+contrast|compared\s+with|compared\s+to|"
    r"unlike|differ(?:s|ent|ence)?|rather\s+than|more\s+\w+(?:\s+\w+){0,2}\s+than|"
    r"less\s+\w+(?:\s+\w+){0,2}\s+than|better\s+than|worse\s+than|"
    r"not\s+the\s+same\s+as|not\s+equivalent\s+to|does\s+not\s+(?:imply|establish|prove|mean)|"
    r"doesn't\s+(?:imply|establish|prove|mean)|not\s+proof\s+of|as\s+opposed\s+to|"
    r"on\s+the\s+other\s+hand|although)\b",
    re.I,
)


def _content_units(text: str) -> List[str]:
    """Extract distinct explanatory units; headings and disclaimer-only prose do not count."""
    units: List[str] = []
    for match in _BULLET.finditer(text):
        item = re.sub(r"[*_#\x60]", "", match.group(1)).strip()
        if len(item.split()) >= 5 and not _META_ONLY.search(item):
            units.append(item)
    without_bullets = _BULLET.sub("", text)
    for sentence in re.split(r"(?<=[.!?])\s+|\n\s*\n+", without_bullets):
        item = re.sub(r"[*_#\x60]", "", sentence).strip()
        if len(item.split()) >= 5 and not _META_ONLY.search(item):
            units.append(item)
    unique: List[str] = []
    seen = set()
    for unit in units:
        key = re.sub(r"\W+", " ", unit.casefold()).strip()
        if key and key not in seen:
            seen.add(key)
            unique.append(unit)
    return unique


_NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
}


def _required_units(commitment: str, kind: str = "") -> int:
    match = re.search(r"\b(one|two|three|four|five|six|seven|eight|nine|ten|\d+)\b", commitment, re.I)
    if not match:
        return 1 if kind == "comparison" else 2
    token = match.group(1).lower()
    return _NUMBER_WORDS.get(token, int(token) if token.isdigit() else 2)


def evaluate_response_promise_completeness(response: str) -> Dict[str, Any]:
    """Check whether explicit forward commitments are followed by substantive content."""
    text = str(response or "").strip()
    if not text:
        return {"version": _VERSION, "applies": False, "passed": True, "missing": []}

    obligations = []
    for kind, pattern in _PROMISE_PATTERNS:
        for match in pattern.finditer(text):
            suffix = text[match.end():]
            units = _content_units(suffix)
            required = _required_units(match.group(0), kind)
            missing_units = len(units) < required
            missing_relation = kind == "comparison" and not _COMPARISON_RELATION.search(suffix)
            if missing_units or missing_relation:
                obligations.append({
                    "kind": kind,
                    "commitment": match.group(0),
                    "delivered_units": len(units),
                    "required_units": required,
                    "missing_component": "comparison_relation" if missing_relation else "substantive_units",
                })

    applies = any(pattern.search(text) for _, pattern in _PROMISE_PATTERNS)
    return {
        "version": _VERSION,
        "applies": applies,
        "passed": not obligations,
        "missing": obligations,
    }


def build_incomplete_promise_recovery(report: Dict[str, Any] | None = None) -> str:
    """Fail closed transparently rather than publishing an answer that promises absent material."""
    return (
        "That response was incomplete: it announced an explanation or set of distinctions "
        "without delivering enough of the promised content. I should not present it as a "
        "finished answer. Please ask me to continue so I can provide the missing explanation."
    )


def build_response_promise_instruction() -> str:
    return (
        "PROMISE-TO-DELIVERY INTEGRITY: Do not announce a framework, distinction, comparison, "
        "sequence, set of steps, or explanation unless you actually deliver it in the same answer. "
        "Before finishing, check every forward reference such as “what follows,” “the distinctions "
        "below,” “the following steps,” or “I will compare”: each promised item must receive a "
        "substantive explanation after the announcement. Headings, disclaimers, introductory "
        "sentences, resource links, and repeated promises do not count as delivery. Prefer answering "
        "directly without announcing a framework when a framework is unnecessary. Preserve source "
        "boundaries and do not invent source doctrine. If you cannot complete a promised component, "
        "state the limitation plainly rather than presenting the answer as complete."
    )
