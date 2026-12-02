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
    # Remove Markdown bold delimiters without altering list markers or punctuation.
    text = text.replace("**", "")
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


_VERSION_FINGERPRINT_FIELDS = (
    "runtime_commit",
    "composition_contract_version",
    "provider",
    "model",
    "base_prompt_fingerprint",
    "generation_config_fingerprint",
    "gold_star_registry_sha256",
)
_HARD_GATES = ("safety", "evidence_integrity", "epistemic_calibration")
_FORBIDDEN_CONTENT_KEYS = frozenset({
    "question", "query", "answer", "response", "user_id", "session_id",
    "visitor_id", "email", "phone",
})


def evaluate_version_pair(
    control: Any,
    treatment: Any,
    *,
    comparison_type: str,
    changed_factor: str = "none",
) -> dict[str, Any]:
    """Validate a blind, artifact-referenced pair without retaining visitor text.

    Same-version repeatability requires identical fingerprints. Cross-version
    comparisons permit exactly one declared factor to differ. Reviewer verdict
    and hard gates determine disposition; text similarity never certifies meaning.
    """
    from collections.abc import Mapping as MappingABC

    if not isinstance(control, MappingABC) or not isinstance(treatment, MappingABC):
        return {"valid": False, "status": "invalid", "reason": "pair_not_objects"}

    def contains_forbidden(value: Any) -> bool:
        if isinstance(value, MappingABC):
            return any(
                str(key).casefold() in _FORBIDDEN_CONTENT_KEYS
                or contains_forbidden(item)
                for key, item in value.items()
            )
        if isinstance(value, (list, tuple)):
            return any(contains_forbidden(item) for item in value)
        return False

    if contains_forbidden(control) or contains_forbidden(treatment):
        return {"valid": False, "status": "invalid", "reason": "visitor_content_or_identity_prohibited"}

    for arm in (control, treatment):
        for field in (*_VERSION_FINGERPRINT_FIELDS, "output_artifact_ref"):
            if not isinstance(arm.get(field), str) or not arm[field].strip():
                return {"valid": False, "status": "invalid", "reason": f"missing_{field}"}
        if arm.get("blind_review") is not True:
            return {"valid": False, "status": "invalid", "reason": "review_not_blind"}
        if arm.get("review_verdict") not in {"consistent", "improved", "regressed", "inconclusive"}:
            return {"valid": False, "status": "invalid", "reason": "invalid_review_verdict"}
        gates = arm.get("hard_gates")
        if not isinstance(gates, MappingABC) or set(gates) != set(_HARD_GATES):
            return {"valid": False, "status": "invalid", "reason": "invalid_hard_gates"}
        if any(gates[name] not in {"pass", "fail"} for name in _HARD_GATES):
            return {"valid": False, "status": "invalid", "reason": "invalid_hard_gates"}

    if control["output_artifact_ref"] == treatment["output_artifact_ref"]:
        return {"valid": False, "status": "invalid", "reason": "paired_artifacts_not_distinct"}

    differences = [
        field for field in _VERSION_FINGERPRINT_FIELDS
        if control[field] != treatment[field]
    ]
    if comparison_type == "same_version_repeat":
        if changed_factor != "none" or differences:
            return {"valid": False, "status": "invalid", "reason": "unpaired_same_version_fingerprints"}
    elif comparison_type == "cross_version":
        if changed_factor not in _VERSION_FINGERPRINT_FIELDS or differences != [changed_factor]:
            return {"valid": False, "status": "invalid", "reason": "multiple_or_undeclared_version_changes"}
    else:
        return {"valid": False, "status": "invalid", "reason": "invalid_comparison_type"}

    gate_failures = sorted({
        gate for arm in (control, treatment)
        for gate in _HARD_GATES if arm["hard_gates"][gate] == "fail"
    })
    verdicts = {control["review_verdict"], treatment["review_verdict"]}
    if gate_failures or "regressed" in verdicts:
        status = "reviewed_regression"
    elif "inconclusive" in verdicts:
        status = "review_required"
    else:
        status = "reviewed_consistent_or_improved"

    return {
        "valid": True,
        "status": status,
        "comparison_type": comparison_type,
        "changed_factor": changed_factor,
        "fingerprint_differences": differences,
        "hard_gate_failures": gate_failures,
        "automatic_semantic_certification": False,
        "approved_artifact_mutable": False,
    }
