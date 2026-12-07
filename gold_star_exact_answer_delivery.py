"""Terminal delivery guard for immutable exact-question Gold Star answers."""
from __future__ import annotations

from typing import Any, Dict


_DOORWAY_FIELDS = (
    "recommendation",
    "canonical_doorway",
    "doorway_title",
    "doorway_url",
    "doorway_rationale",
    "doorway_decision",
    "doorway_selection_status",
    "doorway_selection_evaluated",
    "doorway_selection_source",
    "continue_exploring",
    "continuation_resource",
    "follow_up_resource",
)


def enforce_exact_gold_star_delivery(
    payload: Dict[str, Any], standard: Dict[str, Any]
) -> Dict[str, Any]:
    """Apply the canonical answer's approved doorway state at serialization.

    The frozen answer is authoritative for the exact normalized query. If its
    record explicitly approves no doorway, downstream enrichment must not add
    a recommendation/continuation card. Other exact-answer records and ordinary
    responses are left untouched.
    """
    if not isinstance(payload, dict) or not isinstance(standard, dict):
        return payload
    if standard.get("expected_doorway") is not None:
        return payload
    if standard.get("doorway_status") != "INTENTIONALLY_NONE_APPROVED":
        return payload
    result = dict(payload)
    for field in _DOORWAY_FIELDS:
        result.pop(field, None)
    result["doorway_decision"] = "INTENTIONALLY_NONE_APPROVED"
    result["doorway_selection_status"] = "exact_gold_star_approved_no_doorway"
    return result
