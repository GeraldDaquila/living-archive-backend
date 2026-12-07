"""Canonical exact-query doorway registry for the Living Archive Guide.

Answer text remains composed/frozen by its own authority. This registry only
attaches a separately reviewed Archive continuation when the question exactly
matches an editorially approved entry.
"""
from __future__ import annotations

from typing import Any, Dict


QUERY_DOORWAYS = {
    "what are common signs of a system organized around the wrong purpose?": {
        "title": "Institutional Consciousness",
        "url": "https://geralddaquila.com/institutional-consciousness/",
        "rationale": (
            "Explore how institutions become aware of their assumptions, habits, "
            "blind spots, and recurring patterns—and how they learn and adapt "
            "when their procedures continue while their purpose becomes unclear."
        ),
        "destination_id": 62622,
        "relevance_basis": (
            "Existing published Archive page directly discusses institutional "
            "blind spots, patterns, resistance to information, repeated mistakes, "
            "and procedures continuing while purpose becomes unclear."
        ),
    },
}


_DOORWAY_FIELDS = (
    "recommendation",
    "canonical_doorway",
    "authoritative_doorway",
    "doorway_title",
    "doorway_url",
    "doorway_rationale",
    "doorway_decision",
    "doorway_selection_status",
    "doorway_selection_evaluated",
    "doorway_selection_source",
    "doorway_omission_reason",
    "doorway_omission_exception_reason",
)


def apply_registered_query_doorway(
    payload: Dict[str, Any], query: str
) -> Dict[str, Any]:
    """Attach an approved relevant doorway without modifying answer content.

    Respect explicit user no-handoff requests and safety intents. A registry
    match is exact normalized query only; no fuzzy or cross-question transfer.
    """
    if not isinstance(payload, dict):
        return payload
    intent = str(payload.get("intent") or "").strip().upper()
    if intent in {"SAFETY_INTERRUPT", "SAFETY_CONVERSATION"}:
        return payload
    if payload.get("handoff_pending"):
        return payload
    if payload.get("doorway_selection_source") == "explicit_no_handoff":
        return payload
    if str(payload.get("doorway_omission_reason") or "").strip().casefold() in {
        "user_requested_no_further_reading",
        "user explicitly requested no resource handoff",
    }:
        return payload

    entry = QUERY_DOORWAYS.get(str(query or "").strip().casefold())
    if not isinstance(entry, dict):
        return payload

    result = dict(payload)
    card = {
        "title": entry["title"],
        "url": entry["url"],
        "rationale": entry["rationale"],
    }
    for field in _DOORWAY_FIELDS:
        result.pop(field, None)
    result["recommendation"] = card
    result["canonical_doorway"] = card
    result["authoritative_doorway"] = card
    result["doorway_title"] = card["title"]
    result["doorway_url"] = card["url"]
    result["doorway_rationale"] = card["rationale"]
    result["doorway_decision"] = "selected"
    result["doorway_selection_status"] = "REGISTERED_EXACT_QUERY_RELEVANT_DESTINATION"
    result["doorway_selection_evaluated"] = True
    result["doorway_selection_source"] = "canonical_query_doorway_registry"
    result["doorway_omission_reason"] = None
    result["doorway_omission_exception_reason"] = None
    return result
