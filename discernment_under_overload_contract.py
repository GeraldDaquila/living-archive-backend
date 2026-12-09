"""Question-fit contract for developing discernment under overload.

Reject adjacent decision-governance advice that never explains overload or how
discernment is cultivated. This is an observable task-fit gate, not a semantic
Gold Star certification.
"""
from __future__ import annotations

import re
from typing import Any

VERSION = "1.0"


def is_discernment_under_overload_question(question: str) -> bool:
    q = re.sub(r"\\s+", " ", str(question or "").casefold()).strip()
    discernment = bool(re.search(r"\\b(?:discernment|discern)\\b", q))
    overload = bool(re.search(
        r"\\b(?:overload|overwhelmed|information\\s+overload|too\\s+much\\s+input|"
        r"excessive\\s+demands|conditions\\s+of\\s+overload)\\b", q
    ))
    development = bool(re.search(
        r"\\b(?:develop|cultivate|build|strengthen|improve|practice|learn)\\b", q
    ))
    return discernment and overload and development


def evaluate_discernment_under_overload_response(question: str, answer: str) -> dict[str, Any]:
    """Flag clear neighboring-template answers that omit the core task."""
    text = re.sub(r"\\s+", " ", str(answer or "").casefold()).strip()
    checks = {
        "explains_overload_effect": bool(re.search(
            r"\\b(?:attention|cognitive load|mental bandwidth|working memory|"
            r"competing signals|noise|fragmented|fatigue|saturation)\\b", text
        )),
        "offers_discernment_filter": bool(re.search(
            r"\\b(?:filter|prioriti[sz]e|signal.{0,30}noise|relevance|"
            r"evidence.{0,30}importance|what matters|pause.{0,30}notice)\\b", text
        )),
        "cultivates_capacity_or_practice": bool(re.search(
            r"\\b(?:practice|habit|train|cultivat|strengthen|attention|"
            r"reflect|observe|review|quiet|rest|space|routine)\\b", text
        )),
        "directly_addresses_overload": bool(re.search(
            r"\\b(?:overload|overwhelmed|too much input|competing demands|"
            r"mental bandwidth|cognitive load)\\b", text
        )),
    }
    hard_failures = [name for name, passed in checks.items() if not passed]
    return {
        "version": VERSION,
        "applies": is_discernment_under_overload_question(question),
        "status": "fail" if hard_failures else "pass",
        "checks": checks,
        "hard_failures": hard_failures,
        "reason": "question_fit_missing_core_overload_discernment" if hard_failures else "observable_core_task_fit_present",
        "semantic_certification": False,
    }
