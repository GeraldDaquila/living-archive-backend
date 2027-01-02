"""Inquiry-family classification and Gold Star transfer compatibility.

This module is deliberately dependency-light so retrieval, question contracts,
and response validation can share one conservative boundary without cycles.
A detected family is a routing constraint, not a claim of psychological diagnosis.
"""
from __future__ import annotations

import re
from typing import Any, Dict, Optional

_VERSION = "1.2"

_LIVED_SUBJECT = re.compile(
    r"\b(?:pain|suffer\w*|hurt|grief|loss|bereave\w*|mourning|trauma|"
    r"shame|fear|loneliness|heartbreak|wound\w*|identity|selfhood|personhood|"
    r"belonging|who i am|sense of self)\b",
    re.I,
)
_IDENTITY_FOCUS = re.compile(r"\b(?:identity|selfhood|personhood|belonging|who i am|sense of self|defined by|total identity)\b", re.I)
_LIVED_FRAME = re.compile(
    r"\b(?:hold|carry|bear|live with|cope with|make sense of|process|"
    r"turn(?:ing)? into|become|define|identify with|feel|experience|"
    r"reconcile|integrate|heal|recover|remain|stay)\b",
    re.I,
)
# Keep this a three-signal boundary: metaphysical subject, certainty-seeking,
# and a credible vulnerability or loss cue. Ordinary bereavement language
# should qualify without requiring academic or clinical vocabulary.
_EPISTEMIC_DISTRESS = re.compile(
    r"(?=.*\b(?:metaphysical|spiritual|ultimate|existential|afterlife|life after death|"
    r"soul|heaven|hell|divine|god|consciousness|death|die|died|what happens after death)\b)"
    r"(?=.*\b(?:certainty|certain|truth|proof|know for sure|can anyone know|need to know|"
    r"is there|somewhere|does .{1,45} exist|is .{1,45} real|is .{1,45} somewhere|"
    r"gone forever|never see .{1,45} again)\b)"
    r"(?=.*\b(?:distress|distressed|fear|grief|loss|bereave\w*|mourning|"
    r"panic|overwhelmed|vulnerable|suffering|frighten\w*|anxious|anxiety|"
    r"desperate|died|death of|gone|scared|terrified)\b).*",
    re.I,
)
_TECHNICAL_CACHE_INTEGRITY = re.compile(
    r"(?=.*\b(?:cache|cached|caching|provider\s+outage|provider\s+failure|provider\s+degrad\w*|providers?\s+time\s+out|rate[- ]limit|timeouts?)\b)"
    r"(?=.*\b(?:degraded|incomplete|partial)\b.{0,48}\b(?:answer|response)\b)"
    r"(?=.*\b(?:serve[sd]?|reuse[sd]?|admi[st]t|store[sd]?|persist\w*)\b.{0,100}\b(?:normal|high[- ]quality|verified)\b).*",
    re.I,
)
_NORMALIZED_TECHNICAL_CACHE_INTEGRITY = re.compile(
    r"\b(?:degraded|incomplete|partial)(?:\s+or\s+(?:degraded|incomplete|partial))?\s+(?:answer|response)\b"
    r".{0,120}\b(?:serve[sd]?|reuse[sd]?)\b.{0,80}\b(?:normal|high[- ]quality|verified)\b",
    re.I,
)

_GUIDE_RESPONSE_REQUEST = re.compile(
    r"\b(?:guide|assistant)\b.{0,100}\b(?:respond|answer|handle|support)\b"
    r"|\bhow should\b.{0,80}\b(?:guide|assistant)\b",
    re.I,
)

_ORG_LEARNING_POSITIVE = re.compile(
    r"(?=.*\b(?:organizations?|organisations?|institutions?|companies|agencies|teams?)\b)"
    r"(?=.*\b(?:repeat|repeating|recur|repeated)\b)"
    r"(?=.*\b(?:failure|failures|mistakes|harm)\b)"
    r"(?=.*\b(?:acknowledg\w*|review\w*|report\w*|commitment\w*)\b).*",
    re.I,
)
_ORG_CHANGE_RESISTANCE = re.compile(
    r"(?=.*\b(?:teams?|organizations?|organisations?|institutions?)\b)"
    r"(?=.*\b(?:resist\w*|resistance)\b)"
    r"(?=.*\b(?:organizational|organisational|organization|organisation)\s+change\b).*",
    re.I,
)

_GOVERNANCE_QUERY = re.compile(r"\b(?:community|communities|organization|organisation|institution|team|board|policy|rule|governance|stakeholder)\b", re.I)
_GOVERNANCE_ACTION = re.compile(r"\b(?:decision|decide|authority|accountability|responsibility|outcome|rule|policy|tradeoff|limits?|restrict|allocate)\b", re.I)

_GOVERNANCE_FAMILY = re.compile(
    r"(?:governance|institution|organiz|community|stakeholder|decision|"
    r"accountab|power|authority|rule|policy|tradeoff|trade_off|"
    r"ethical_governance|systems_consequence|preaction)",
    re.I,
)


def classify_inquiry_family(query: str) -> Dict[str, Any]:
    """Identify a narrow lived/reflective family before generic task verbs."""
    text = re.sub(r"\s+", " ", str(query or "")).strip()
    if not text:
        return {"version": _VERSION, "family": "unknown", "confidence": "none", "signals": [], "identity_focus": False}
    # Interpersonal boundary questions are lived/relational inquiries even
    # when they do not use the narrower pain, fear, or identity vocabulary.
    # Require both a relationship subject and a concrete boundary/distance cue
    # so ordinary abstract uses of "relationship" are not swept into this family.
    if (
        re.search(r"\\b(?:friendship|friendships|relationship|relationships|partner|partners)\\b", text, re.I)
        and re.search(r"\\b(?:boundar\\w*|distant|distance|inconsistent|pressur\\w*|abandon\\w*|withdraw\\w*|respect\\w*)\\b", text, re.I)
    ):
        return {
            "version": _VERSION,
            "family": "personal_lived_reflective",
            "confidence": "high",
            "signals": ["interpersonal_relationship_subject", "boundary_or_distance_cue"],
            "identity_focus": False,
        }

    if _EPISTEMIC_DISTRESS.search(text):
        family = "epistemic_distress_guidance" if _GUIDE_RESPONSE_REQUEST.search(text) else "epistemic_distress"
        return {
            "version": _VERSION,
            "family": family,
            "confidence": "high",
            "signals": ["metaphysical_or_spiritual_claim", "certainty_seeking", "distress_or_vulnerability"],
            "identity_focus": False,
        }

    if (
        _TECHNICAL_CACHE_INTEGRITY.search(text)
        or _NORMALIZED_TECHNICAL_CACHE_INTEGRITY.search(text)
    ):
        return {
            "version": _VERSION,
            "family": "technical_cache_integrity",
            "confidence": "high",
            "signals": [
                "cache_integrity",
                "provider_health_vs_answer_quality",
                "degraded_answer_reuse_risk",
            ],
            "identity_focus": False,
        }
    if re.search(r"\b(?:garden|gardens|orchard|farm|land|watershed|place)\b", text, re.I) and re.search(r"\b(?:organize|organise|manage|plan|maintain|grow|cultivate|steward|design)\w*\b", text, re.I):
        return {"version": _VERSION, "family": "place_stewardship_operations", "confidence": "high", "signals": ["place_subject", "operational_intent"], "identity_focus": False}
    if re.search(r"^\s*what\s+is\s+(?:individual\s+)?(?:freedom|liberty|autonomy)\s*\??$", text, re.I):
        return {"version": _VERSION, "family": "philosophical_definition", "confidence": "high", "signals": ["concept_definition_request"], "identity_focus": False}
    if _ORG_LEARNING_POSITIVE.search(text):
        return {"version": _VERSION, "family": "institutional_learning", "confidence": "high", "signals": ["organizational_subject", "repeated_failure", "acknowledgment_or_review"], "identity_focus": False}
    if _ORG_CHANGE_RESISTANCE.search(text):
        return {"version": _VERSION, "family": "organizational_change_resistance", "confidence": "high", "signals": ["organizational_subject", "change_resistance"], "identity_focus": False}
    if _GOVERNANCE_QUERY.search(text) and _GOVERNANCE_ACTION.search(text):
        return {"version": _VERSION, "family": "institutional_governance", "confidence": "high", "signals": ["governance_subject", "governance_action"], "identity_focus": bool(_IDENTITY_FOCUS.search(text))}
    subject = _LIVED_SUBJECT.search(text)
    frame = _LIVED_FRAME.search(text)
    if subject and frame:
        return {
            "version": _VERSION,
            "family": "personal_lived_reflective",
            "confidence": "high",
            "signals": [subject.group(0).casefold(), frame.group(0).casefold()],
            "identity_focus": bool(_IDENTITY_FOCUS.search(text)),
        }
    return {"version": _VERSION, "family": "unknown", "confidence": "none", "signals": [], "identity_focus": False}


def lesson_transfer_compatibility(
    query: str,
    lesson: Any,
    *,
    inquiry: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Fail closed when a lived inquiry is paired with an institutional lesson.

    Callers evaluating multiple lessons for one visitor query may pass the
    already-computed inquiry classification to avoid repeating regex work.
    Omitting it preserves the original public call contract.
    """
    inquiry = inquiry if inquiry is not None else classify_inquiry_family(query)
    family = inquiry["family"]
    reasoning_family = str((lesson or {}).get("reasoning_family") or "").strip()
    if reasoning_family == "compassionate_epistemic_grounding_during_metaphysical_distress":
        if family in {"epistemic_distress", "epistemic_distress_guidance"}:
            return {
                "compatible": True,
                "reason": "approved_metaphysical_distress_structural_discipline",
                "inquiry_family": family,
            }
        return {
            "compatible": False,
            "reason": "metaphysical_distress_scope_required",
            "inquiry_family": family,
            "lesson_family": reasoning_family,
        }

    if family in {"epistemic_distress", "epistemic_distress_guidance"}:
        allowed = {"humane_orientation", "epistemic_humility_under_distress"}
        if reasoning_family in allowed:
            return {"compatible": True, "reason": "approved_epistemic_distress_family", "inquiry_family": family}
        return {
            "compatible": False,
            "reason": "cross_family_transfer_blocked",
            "inquiry_family": family,
            "lesson_family": reasoning_family or "unknown",
        }

    if family in {"place_stewardship_operations", "philosophical_definition"}:
        community_policy_families = {
            "community_freedom_shared_responsibility_proportionate_decision",
            "community_rule_design_personal_liberty_shared_obligations",
        }
        if reasoning_family in community_policy_families:
            return {"compatible": False, "reason": "community_policy_subject_mismatch", "inquiry_family": family, "lesson_family": reasoning_family}

    if family == "institutional_learning":
        if reasoning_family == "organizational_acknowledgment_without_institutional_learning":
            return {"compatible": True, "reason": "approved_institutional_learning_family", "inquiry_family": family}
        return {"compatible": False, "reason": "cross_family_transfer_blocked", "inquiry_family": family, "lesson_family": reasoning_family or "unknown"}

    if family == "organizational_change_resistance":
        if reasoning_family == "organizational_acknowledgment_without_institutional_learning":
            return {"compatible": False, "reason": "adjacent_organizational_family_blocked", "inquiry_family": family, "lesson_family": reasoning_family}

    if family == "technical_cache_integrity":
        if reasoning_family == "technical_cache_integrity":
            return {
                "compatible": True,
                "reason": "approved_technical_cache_integrity_family",
                "inquiry_family": family,
            }
        return {
            "compatible": False,
            "reason": "cross_family_transfer_blocked",
            "inquiry_family": family,
            "lesson_family": reasoning_family or "unknown",
        }
    if family != "personal_lived_reflective":
        return {"compatible": True, "reason": "no_lived_family_boundary", "inquiry_family": family}
    q = str(query or "").casefold()
    # The broad humane-orientation lesson is the only default candidate for
    # a lived inquiry. More specialized lessons require their own explicit
    # subject cues; identity or pain vocabulary alone cannot activate them.
    allowed = {"humane_orientation"}
    if re.search(r"\b(?:relationship|relational|development|social conditions|community support)\b", q):
        allowed.add("relational_human_development_with_epistemic_boundary")
    if re.search(r"\b(?:inherit\w*|legacy|family history|harmful pattern|past generations)\b", q):
        allowed.add("continuity_without_preserving_harmful_inheritance")
    if re.search(r"\b(?:therapy|therapist|clinical|professional care|self.inquiry|reflection)\b", q):
        allowed.add("reflection_orientation_vs_therapy_professional_boundary")
    if re.search(r"\b(?:felt true|feels true|belief|claim|resonat|emotionally compelling)\b", q):
        allowed.add("felt_truth_claim_discernment")
    if re.search(r"\b(?:soul|oversoul|personality)\b", q):
        allowed.add("personality_soul_oversoul_discernment")
    pain_subject = bool(re.search(r"\b(?:pain|suffer\w*|hurt|wound\w*)\b", q))
    if inquiry.get("identity_focus") and pain_subject:
        allowed.add("pain_identity_distinction_and_self_continuity")
    if reasoning_family in allowed and not _GOVERNANCE_FAMILY.search(reasoning_family):
        return {
            "compatible": True,
            "reason": "approved_lived_reflective_family",
            "inquiry_family": family,
        }
    return {
        "compatible": False,
        "reason": "cross_family_transfer_blocked",
        "inquiry_family": family,
        "lesson_family": reasoning_family or "unknown",
    }
