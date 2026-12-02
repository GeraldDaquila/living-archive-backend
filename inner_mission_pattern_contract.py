"""Question-scoped contract for recurring inner memories, callings, and symbolic patterns.

It separates observable recurrence from psychological, values-based, and spiritual
interpretation. The framework is reflective, never diagnostic or a universal cause.
"""
from __future__ import annotations

import re
from typing import Any

QUESTION_PATTERN = re.compile(
    r"(?=.*\\b(?:inner\\s+)?(?:memory|memories|calling|callings|symbolic\\s+pattern|recurring\\s+pattern|life\\s+pattern)\\b)"
    r"(?=.*\\b(?:return|returning|repeat|repeating|recurr|across\\s+(?:different\\s+)?chapters|keeps\\s+showing\\s+up)\\b).*",
    re.I | re.S,
)


def is_inner_mission_pattern_question(question: str) -> bool:
    return bool(QUESTION_PATTERN.search(" ".join(str(question or "").split())))


def build_inner_mission_pattern_instruction(question: str = "") -> str:
    if not is_inner_mission_pattern_question(question):
        return ""
    return (
        "RECURRING INNER-PATTERN DISCERNMENT: Treat recurrence as an observation, not "
        "evidence of a hidden memory, unresolved wound, psychological deficit, spiritual "
        "message, or predetermined mission. Never diagnose the visitor or assert an "
        "unhealed void. First distinguish what repeats from the visitor's interpretation "
        "of it. Where useful, present psychological/projection, values/calling, and "
        "symbolic/spiritual perspectives as separate optional lenses, not established "
        "causes. Explicitly allow ordinary alternatives such as familiar environments, "
        "habit, recurring roles, selective attention, and coincidence. Treat the Inner "
        "Mission Spiral only as a reflective framework, not a diagnosis or universal "
        "explanation. Offer a proportionate method: record context and observable details, "
        "notice differences and counterexamples, compare multiple explanations, and choose "
        "only a grounded action consistent with the visitor's own values. Do not recommend "
        "major decisions based solely on a symbol or feeling. Invite a concrete example "
        "before personalizing. Do not claim that this framework is a verified scientific "
        "or canonical explanation unless a relevant source establishes that claim."
    )


def evaluate_inner_mission_pattern_response(question: str, response: str) -> dict[str, Any]:
    if not is_inner_mission_pattern_question(question):
        return {"applies": False, "passed": True, "missing": []}
    text = " ".join(str(response or "").casefold().split())
    checks = {
        "recurrence_not_cause": bool(re.search(r"recurrence alone.{0,100}(?:does not|cannot).{0,60}(?:tell|prove|establish)", text)),
        "no_unfounded_diagnosis": not bool(re.search(r"unhealed (?:internal )?void|you have an unresolved (?:wound|core need)|your psyche is signaling", text)),
        "distinct_interpretive_lenses": all(term in text for term in ("psychological", "values", "symbolic")),
        "alternative_explanations": all(term in text for term in ("habit", "selective attention", "coincidence")),
        "counterexample_or_change": bool(re.search(r"counterexample|occasion when the pattern did not|what changes", text)),
        "visitor_agency": bool(re.search(r"your own values|value you endorse|what you want to do", text)),
        "grounded_action_boundary": bool(re.search(r"major decision.{0,100}(?:solely|based only)", text)),
        "concrete_example_invitation": bool(re.search(r"(?:share|offer|give).{0,50}concrete example", text)),
    }
    missing = [name for name, passed in checks.items() if not passed]
    return {"applies": True, "passed": not missing, "checks": checks, "missing": missing}


def build_inner_mission_pattern_recovery() -> str:
    """Return a bounded, calibrated visitor answer satisfying this contract."""
    return (
        "A recurring inner memory, calling, or symbolic pattern can be worth exploring, "
        "especially when it appears across different chapters of your life. But recurrence "
        "alone does not tell us why it is happening. It does not prove an unresolved core "
        "need, a hidden memory, a spiritual message, or a predetermined mission. Begin by "
        "separating what you notice from the meaning you may be giving it.\n\n"
        "Describe the pattern concretely: what repeats—a symbol, situation, relationship "
        "dynamic, choice, or feeling? When does it appear, what is happening around it, and "
        "what changes each time? This keeps observation distinct from interpretation.\n\n"
        "You can explore several lenses without treating any as a conclusion. A "
        "psychological or projection lens asks how earlier needs, fears, or expectations "
        "may shape your interpretation; recurrence alone does not establish projection. "
        "A values or calling lens asks whether the pattern points toward a commitment or "
        "contribution that matters to you, tested against your considered choices and "
        "actions. A symbolic or spiritual lens may offer meaning within your own tradition "
        "without proving an objectively verified message or instruction.\n\n"
        "The Inner Mission Spiral can be used as a reflective framework, not a diagnosis "
        "or universal explanation. Other possibilities include familiar environments, "
        "habit, recurring roles, selective attention, and coincidence. More than one "
        "explanation may fit, and it is reasonable to leave the meaning open.\n\n"
        "Try recording each occurrence's context, feeling, and action before interpreting "
        "it. Note what repeats and what changes; include a counterexample or an occasion "
        "when the pattern did not appear. Compare two or three explanations and ask what "
        "would support or weaken each. If you choose to act, begin with a small step "
        "consistent with your own values; avoid a major decision based solely on a symbol "
        "or feeling.\n\n"
        "The aim is not to force a hidden meaning from every recurrence, but to understand "
        "what is happening and decide what you want to do with that understanding. If you "
        "share one concrete example, we can examine it without assuming its meaning in advance."
    )
