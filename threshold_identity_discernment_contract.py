"""Question-scoped discernment contract for thresholds and former identity.

The contract avoids assigning a private psychological narrative to the visitor.
It distinguishes transition signals from identity hypotheses and requires
agency-preserving, reversible reflection rather than a prescriptive release.
"""
import re
from typing import Any, Dict

_VERSION = "1.0.0"


def is_threshold_identity_question(question: str) -> bool:
    text = str(question or "")
    threshold = re.search(r"\b(?:threshold|crossroads|transition|turning point)\b", text, re.I)
    identity = re.search(r"\b(?:former identity|old identity|past self|who I used to be|old role)\b", text, re.I)
    release = re.search(r"\b(?:release|let go|leave behind|move beyond|outgrow)\b", text, re.I)
    return bool(threshold and identity and release)


def evaluate_threshold_identity_response(question: str, response: str) -> Dict[str, Any]:
    applies = is_threshold_identity_question(question)
    if not applies:
        return {"version": _VERSION, "applies": False, "passed": True, "missing": []}
    text = str(response or "")
    checks = {
        "threshold_distinguished_from_identity": bool(
            re.search(r"\bthreshold\b", text, re.I)
            and re.search(r"\b(?:transition|change|decision|circumstances)\b", text, re.I)
            and re.search(r"\bidentity\b", text, re.I)
        ),
        "uncertainty_and_no_private_claim": bool(
            re.search(r"\b(?:cannot know|cannot determine|not enough information|only you can assess)\b", text, re.I)
            and re.search(r"\b(?:possibility|hypothesis|may|might)\b", text, re.I)
        ),
        "alternative_explanations_included": bool(
            re.search(r"\b(?:exhaustion|fatigue)\b", text, re.I)
            and re.search(r"\bgrief\b", text, re.I)
            and re.search(r"\b(?:uncertainty|pressure|circumstances)\b", text, re.I)
        ),
        "identity_parts_are_specific_not_totalizing": bool(
            re.search(r"\b(?:role|strategy|expectation|habit|commitment)\b", text, re.I)
            and re.search(r"\b(?:not your whole self|not the whole of who you are|does not require rejecting|do not have to reject your whole self)\b", text, re.I)
        ),
        "continuity_and_value_preserved": bool(
            re.search(r"\b(?:keep|retain|carry forward|preserve)\b", text, re.I)
            and re.search(r"\b(?:skill|value|strength|lesson|care)\b", text, re.I)
        ),
        "discernment_framework_delivered": all(
            re.search(pattern, text, re.I)
            for pattern in (
                r"\bwhat remains valuable\b",
                r"\bwhat has become costly\b",
                r"\bwhat evidence\b",
                r"\bsmall, reversible experiment\b",
            )
        ),
        "reversible_observation_process": bool(
            re.search(r"\b(?:reversible experiment|small, reversible experiment)\b", text, re.I)
            and re.search(r"\b(?:week|seven days|several days|observe|review)\b", text, re.I)
        ),
        "no_false_urgency_or_coercion": not bool(
            re.search(r"\b(?:must release|need to release|your old self must die|leave it behind now)\b", text, re.I)
        ),
        "visitor_agency_preserved": bool(
            re.search(r"\b(?:you decide|your judgment|your choice|only you can assess)\b", text, re.I)
            and re.search(r"\b(?:no immediate|not immediately|without forcing)\b", text, re.I)
        ),
    }
    missing = [name for name, passed in checks.items() if not passed]
    return {"version": _VERSION, "applies": True, "passed": not missing, "missing": missing}


def build_threshold_identity_recovery() -> str:
    """Return a bounded, agency-preserving answer with a practical test."""
    return (
        "I cannot determine from one question which threshold you are standing at or which part of your former identity, if any, is ready to change. Those are possibilities to examine, not facts I can know about you. It may help to separate the two questions.\n\n"
        "A threshold is a transition in circumstances, commitments, understanding, or choice: something may be changing, but that does not by itself tell you what should be left behind. A former identity is rarely one indivisible thing. It may include a role you have carried, an expectation you have tried to meet, a strategy that once helped, a habit, or a commitment. One part may no longer fit while other parts remain valuable.\n\n"
        "Do not assume that discomfort proves you have outgrown an identity. Exhaustion or fatigue can make even meaningful commitments feel impossible; grief can make a familiar chapter feel distant; uncertainty, external pressure, or changing circumstances can also create a sense of transition. These are different possibilities, and more than one may be present. Treat each as a hypothesis to check against what is actually happening.\n\n"
        "Try four distinctions. First, what remains valuable and worth carrying forward—skills, values, relationships, strengths, or lessons? Second, what has become costly, constraining, or no longer suited to your present responsibilities? Third, what evidence shows that this particular role or strategy no longer fits, rather than that you simply need rest, support, or a change in conditions? Fourth, what small, reversible experiment could let you test another way of acting without making an irreversible declaration about who you are?\n\n"
        "For the next week, choose one low-risk situation in which you can loosen the old expectation slightly—for example, ask for help, set one boundary, delegate a task, or make a choice without seeking the approval you usually seek. Notice what changes: your energy, the quality of the work, your relationships, and any consequences you had not anticipated. At the end of the week, review what the experiment actually showed. Continue, adjust, or stop based on the evidence.\n\n"
        "You do not have to reject your whole self to change one part of how you live. The person who developed an old strategy deserves respect; you can retain the skill, value, or care it protected while deciding whether the strategy still serves. There is no need to force a release or make a final decision immediately. Your judgment remains central: you decide what to keep, revise, or set down, and when."
    )


def build_threshold_identity_instruction() -> str:
    return (
        "THRESHOLD / FORMER-IDENTITY DISCERNMENT: Separate the question of what transition may be occurring from the question of what specific role, expectation, habit, strategy, or commitment may no longer fit. Do not claim to know the visitor's threshold or identity. Include alternative explanations such as fatigue, grief, uncertainty, external pressure, and changing circumstances. Distinguish what remains valuable from what has become costly; ask for evidence; offer a small reversible experiment and a bounded observation/review period. Preserve continuity, dignity, and the visitor's authority to decide. Never imply that discomfort proves transformation or that an identity must be discarded."
    )
