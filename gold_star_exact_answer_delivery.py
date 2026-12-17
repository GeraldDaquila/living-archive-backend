"""Terminal delivery guard for immutable exact-question Gold Star answers."""
from __future__ import annotations

from typing import Any, Dict


_DOORWAY_FIELDS = (
    "recommendation", "canonical_doorway", "doorway", "authoritative_doorway",
    "doorway_title", "doorway_url", "doorway_rationale", "doorway_decision",
    "doorway_selection_status", "doorway_selection_evaluated",
    "doorway_selection_source", "continue_exploring", "continuation_resource",
    "follow_up_resource",
)


def enforce_exact_gold_star_delivery(
    payload: Dict[str, Any], standard: Dict[str, Any]
) -> Dict[str, Any]:
    """Enforce exact-question Gold Star answer and editorial doorway authority.

    Canonical answer remains immutable. A relevant, explicitly approved doorway
    replaces generic enrichment; an intentional omission remains honored only
    when no relevant doorway has since been editorially approved.
    """
    if not isinstance(payload, dict) or not isinstance(standard, dict):
        return payload
    result = dict(payload)
    # Exact-question approved response is terminal authority: restore the
    # immutable registry text before any doorway/enrichment handling. Generic
    # composition must never survive in the visitor response for this query.
    expected_response = standard.get("expected_response")
    if isinstance(expected_response, str) and expected_response.strip():
        result["response"] = expected_response
    doorway = standard.get("expected_doorway")
    if isinstance(doorway, dict) and doorway.get("url") and doorway.get("title"):
        for field in _DOORWAY_FIELDS:
            result.pop(field, None)
        card = {
            "title": doorway["title"],
            "url": doorway["url"],
        }
        # The shared WordPress doorway renderer requires rationale inside the
        # card object. A sibling doorway_rationale field is not consumed when
        # recommendation{} is already present.
        rationale = str(doorway.get("rationale") or "").strip()
        if rationale:
            card["rationale"] = rationale
        result["recommendation"] = card
        result["canonical_doorway"] = card
        # Keep every public doorway alias coherent with the same approved card.
        result["continue_exploring"] = card
        result["continuation_resource"] = card
        result["follow_up_resource"] = card
        result["doorway"] = card
        result["authoritative_doorway"] = card
        result["doorway_title"] = card["title"]
        result["doorway_url"] = card["url"]
        result["doorway_rationale"] = str(doorway.get("rationale") or "").strip()
        result["doorway_decision"] = "selected"
        result["doorway_selection_status"] = "exact_gold_star_relevant_doorway_approved"
        result["doorway_selection_evaluated"] = True
        result["doorway_selection_source"] = "canonical_gold_star_registry"
        return result
    # Observed but unverified doorway metadata is provenance, not visitor
    # authority. An exact approved answer must not resurrect it through generic
    # enrichment or a compatibility alias.
    if standard.get("doorway_status") not in {
        "INTENTIONALLY_NONE_APPROVED",
        "OBSERVED_UNVERIFIED_NOT_APPROVED",
        "LEGACY_INCOMPLETE_NOT_APPROVED",
    }:
        return result
    for field in _DOORWAY_FIELDS:
        result.pop(field, None)
    result["doorway_decision"] = "INTENTIONALLY_NONE_APPROVED"
    result["doorway_selection_status"] = (
        "exact_gold_star_approved_no_doorway"
        if standard.get("doorway_status") == "INTENTIONALLY_NONE_APPROVED"
        else "exact_gold_star_unverified_doorway_suppressed"
    )
    return result
