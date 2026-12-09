"""Question-fit contract for developing discernment under overload.

Reject adjacent decision-governance advice that never explains overload or how
discernment is cultivated. This is an observable task-fit gate, not a semantic
Gold Star certification.
"""
from __future__ import annotations

import re
from typing import Any

VERSION = "2.1"


def is_discernment_under_overload_question(question: str) -> bool:
    q = re.sub(r"\s+", " ", str(question or "").casefold()).strip()
    discernment = bool(re.search(r"\b(?:discernment|discern)\b", q))
    overload = bool(re.search(
        r"\b(?:overload|overwhelmed|information\s+overload|too\s+much\s+input|"
        r"excessive\s+demands|conditions\s+of\s+overload)\b", q
    ))
    development = bool(re.search(
        r"\b(?:develop|cultivate|build|strengthen|improve|practice|learn)\b", q
    ))
    return discernment and overload and development


def evaluate_discernment_under_overload_response(question: str, answer: str) -> dict[str, Any]:
    """Flag clear neighboring-template answers that omit the core task."""
    text = re.sub(r"\s+", " ", str(answer or "").casefold()).strip()
    checks = {
        "explains_overload_effect": bool(re.search(r"\\b(?:attention|working memory|cognitive load|mental bandwidth|fragmented|fatigue|competing signals|noise)\\b", text)),
        "distinguishes_discernment_from_efficiency": bool(re.search(r"\\b(?:not merely|not simply|discernment is not|rather than|judgment|perceive|weigh|distinguish)\\b", text)),
        "offers_discernment_filter": bool(re.search(r"\\b(?:signal.{0,35}noise|fact.{0,25}assumption|evidence|relevance|what is at stake|what matters|filter)\\b", text)),
        "includes_values_consequences_or_missing_perspective": bool(re.search(r"\\b(?:values|consequences|perspective|people|longer.term|impact|whose|alternative view)\\b", text)),
        "describes_repeatable_development_cycle": bool(re.search(r"\\b(?:practice|cycle|repeated|review|reflect|notice|observe|over time|habit)\\b", text)),
        "includes_uncertainty_and_proportionate_action": bool(re.search(r"\\b(?:uncertain|uncertainty|provisional|defer|humble|unknown|proportionate|assumed)\\b", text)),
        "offers_specific_capacity_building_practices": bool(re.search(r"\\b(?:rest|quiet reflection|feedback|boundaries|perspective|small|reversible|attention|pause)\\b", text)),
        "directly_addresses_overload": bool(re.search(r"\\b(?:overload|overwhelmed|too much input|competing demands|cognitive load)\\b", text)),
    }
    hard_failures = [name for name, passed in checks.items() if not passed]
    return {
        "version": VERSION,
        "applies": is_discernment_under_overload_question(question),
        "status": "fail" if hard_failures else "pass",
        "checks": checks,
        "hard_failures": hard_failures,
        "reason": "developmental_discernment_quality_missing" if hard_failures else "observable_developmental_task_fit_present",
        "semantic_certification": False,
    }
