"""Gold Star response integrity and version-drift contract.

This contract distinguishes immutable approved artifacts from generated
responses that may legitimately vary. It classifies observable textual drift;
it never claims semantic equivalence without independent review.
"""
from __future__ import annotations

import html
import re
import unicodedata
from typing import Any, Mapping

VERSION = "1.0"
AUTHORITY_MODES = frozenset({
    "EXEMPLAR_ONLY",
    "SEMANTIC_REFERENCE",
    "EXACT_RESPONSE_AUTHORITY",
    "DETERMINISTIC_FALLBACK",
})
VARIATION_CLASSES = frozenset({
    "exact",
    "presentation_only",
    "substantive",
    "invalid",
})


def authority_mode(capabilities: Any) -> str:
    """Resolve only explicitly declared authority; never infer authority from approval."""
    if not isinstance(capabilities, Mapping):
        return "UNDECLARED"
    if capabilities.get("exact_answer_authority") is True:
        return "EXACT_RESPONSE_AUTHORITY"
    if capabilities.get("deterministic_fallback") is True:
        return "DETERMINISTIC_FALLBACK"
    if capabilities.get("semantic_reference") is True:
        return "SEMANTIC_REFERENCE"
    if capabilities.get("generation_class") == "user_approved_response_quality_exemplar":
        return "EXEMPLAR_ONLY"
    return "UNDECLARED"


def _presentation_normalize(value: Any) -> str:
    """Remove presentation-only markup and whitespace while preserving wording."""
    text = html.unescape(str(value or ""))
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"<[^>]*>", " ", text)
    # Remove only common inline emphasis markers; retain list markers and punctuation.
    text = re.sub(r"(?<!\\*)\\*\\*(.*?)\\*\\*(?!\\*)", r"\\1", text)
    text = re.sub(r"(?<!_)_(.*?)_(?!_)", r"\\1", text)
    return re.sub(r"\\s+", " ", text).strip()


def classify_response_variation(approved_response: Any, observed_response: Any) -> dict[str, Any]:
    """Classify exact, presentation-only, or substantive text drift."""
    approved = str(approved_response or "").strip()
    observed = str(observed_response or "").strip()
    if not approved or not observed:
        return {"valid": False, "variation": "invalid", "reason": "missing_response"}
    if approved == observed:
        return {"valid": True, "variation": "exact", "semantic_equivalence": "not_assessed"}
    if _presentation_normalize(approved) == _presentation_normalize(observed):
        return {
            "valid": True,
            "variation": "presentation_only",
            "semantic_equivalence": "wording_preserved_presentation_changed",
        }
    return {
        "valid": True,
        "variation": "substantive",
        "semantic_equivalence": "not_assessed",
    }


def evaluate_repeat_response(
    *,
    capabilities: Any,
    approved_response: Any,
    observed_response: Any,
    exact_question_match: bool,
    fallback_condition_met: bool = False,
) -> dict[str, Any]:
    """Apply the authority boundary and return a fail-closed drift disposition.

    Semantic review is deliberately external: this function cannot certify that
    two differently worded answers mean the same thing.
    """
    mode = authority_mode(capabilities)
    if mode not in AUTHORITY_MODES:
        return {"valid": False, "status": "authority_undeclared", "authority_mode": mode}

    comparison = classify_response_variation(approved_response, observed_response)
    if not comparison["valid"]:
        return {"valid": False, "status": "invalid_response_pair", "authority_mode": mode}

    variation = comparison["variation"]
    if mode == "EXACT_RESPONSE_AUTHORITY" and exact_question_match:
        status = "pass" if variation == "exact" else "authority_violation"
    elif mode == "DETERMINISTIC_FALLBACK" and fallback_condition_met:
        status = "pass" if variation == "exact" else "fallback_authority_violation"
    elif variation == "exact":
        status = "pass"
    elif variation == "presentation_only":
        status = "presentation_review"
    else:
        status = "blind_quality_review_required"

    return {
        "valid": True,
        "status": status,
        "authority_mode": mode,
        "variation": variation,
        "semantic_equivalence": comparison["semantic_equivalence"],
        "automatic_semantic_certification": False,
        "original_artifact_mutable": False,
    }
