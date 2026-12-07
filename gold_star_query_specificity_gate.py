"""Fail-closed semantic review contract for Gold Star candidate quality.

Automated similarity, registry labels, provider claims, and exact-span evidence
are signals/provenance only. They cannot certify that an answer resolves the
question asked. This module validates a structured human semantic-review packet
and returns a promotion disposition; it does not generate or score answers.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

REQUIRED_REVIEW_FIELDS = frozenset({
    "question_subject",
    "requested_operation_or_comparison",
    "material_constraints",
    "answer_specific_contribution",
    "counterfactual_difference",
    "recurrence_audit_ref",
    "viewpoint_symmetry",
    "factuality_and_uncertainty",
    "reviewer_disposition",
})
FAILURE_CODES = frozenset({
    "query_specificity_failure",
    "generic_template_recurrence",
    "counterfactual_interchangeability",
    "viewpoint_symmetry_failure",
    "factuality_or_uncertainty_failure",
})
POSITIVE = "query_specific_and_semantically_relevant"
NEGATIVE = "not_query_specific"
REVIEW_REQUIRED = "semantic_review_required"


def validate_query_specificity_review(packet: Any) -> dict[str, Any]:
    """Validate reviewer evidence; never treat automated/provider assertion as approval."""
    if not isinstance(packet, Mapping):
        return {"valid": False, "disposition": REVIEW_REQUIRED,
                "reason_codes": ["review_packet_missing"], "missing_fields": sorted(REQUIRED_REVIEW_FIELDS)}
    missing = sorted(REQUIRED_REVIEW_FIELDS - set(packet))
    if missing:
        return {"valid": False, "disposition": REVIEW_REQUIRED,
                "reason_codes": ["review_packet_incomplete"], "missing_fields": missing}
    text_fields = REQUIRED_REVIEW_FIELDS - {"reviewer_disposition"}
    if any(not isinstance(packet.get(key), str) or not packet[key].strip()
           for key in text_fields):
        return {"valid": False, "disposition": REVIEW_REQUIRED,
                "reason_codes": ["review_evidence_empty"], "missing_fields": []}
    verdict = packet.get("reviewer_disposition")
    if verdict == "pass":
        return {"valid": True, "disposition": POSITIVE, "reason_codes": [],
                "missing_fields": [], "human_review_required": False,
                "promotion_eligible": True}
    if verdict == "fail":
        codes = packet.get("failure_reason_codes")
        if not isinstance(codes, list) or not codes or any(code not in FAILURE_CODES for code in codes):
            return {"valid": False, "disposition": REVIEW_REQUIRED,
                    "reason_codes": ["failure_reason_code_missing_or_invalid"],
                    "missing_fields": []}
        return {"valid": True, "disposition": NEGATIVE, "reason_codes": sorted(set(codes)),
                "missing_fields": [], "human_review_required": False,
                "promotion_eligible": False}
    if verdict == "inconclusive":
        return {"valid": True, "disposition": REVIEW_REQUIRED,
                "reason_codes": ["semantic_review_inconclusive"], "missing_fields": [],
                "human_review_required": True, "promotion_eligible": False}
    return {"valid": False, "disposition": REVIEW_REQUIRED,
            "reason_codes": ["reviewer_disposition_invalid"], "missing_fields": []}


def promotion_allowed(*, specificity_review: Any, existing_quality_gates_pass: bool) -> bool:
    """Promotion requires this semantic review plus all other governed quality gates."""
    result = validate_query_specificity_review(specificity_review)
    return bool(result.get("promotion_eligible") is True and existing_quality_gates_pass)
