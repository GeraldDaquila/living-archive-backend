"""Canonical exact-query doorway registry for the Living Archive Guide.

Answer text remains composed/frozen by its own authority. This registry only
attaches a separately reviewed Archive continuation when the question exactly
matches an editorially approved entry.
"""
from __future__ import annotations

from typing import Any, Dict


QUERY_DOORWAYS = {
    "explain the constitutional foundations of the living archive to an intelligent reader who has never encountered it. identify the authoritative role of the t4 codices, distinguish the codices from the public living archive translation layer, and explain how a reader can verify whether an interpretation is faithful to its source.": {
        "title": "Living Archive Constitutional Register",
        "url": "https://geralddaquila.com/living-archive-constitutional-register/",
        "rationale": (
            "The Constitutional Register is the public constitutional reference collection that recovers and organizes the enduring architecture underlying the Living Archive and its constitutional source corpus. It explicitly distinguishes the source corpus from public constitutional translation and interpretation."
        ),
        "destination_id": 72846,
        "relevance_basis": (
            "Published WordPress page ID 72846 is titled Living Archive Constitutional Register and describes its role as a constitutional reference collection, preserving the distinction between constitutional source texts and public translation."
        ),
    },
    "explain the governance architecture presented in the living archive. identify the relevant institutions, their functions, their relationships, and the boundaries of their respective authority. distinguish what the source texts explicitly establish from what would require further interpretation.": {
        "title": "Constitutional Architecture",
        "url": "https://geralddaquila.com/constitutional-architecture/",
        "rationale": (
            "This reference hub explicitly maps the relationship between the T4 Codices, the Living Archive, and the Stewardship Institute, and distinguishes source authority, recovered constitutional architecture, public translation, and institutional operationalization."
        ),
        "destination_id": 72739,
        "relevance_basis": (
            "Published WordPress page ID 72739 identifies itself as a canonical reference hub derived from the T4 Constitutional Corpus and states the respective roles of the T4 Codices, Constitutional Architecture, Living Archive, and Stewardship Institute."
        ),
    },
    "a reader asks the system to establish a particular proposition about the living archive, but the retrieved material is incomplete, ambiguous, contradictory, or unavailable. explain exactly what can be established, what remains uncertain, and what further retrieval or verification is necessary.": {
        "title": "Constitutional Retrieval Protocol",
        "url": "https://geralddaquila.com/constitutional-retrieval-protocol/",
        "rationale": (
            "The Constitutional Retrieval Protocol defines the methodological standards for recovering and verifying constitutional architecture from the Living Archive source corpus, including the evidence and provenance discipline needed before a proposition is established."
        ),
        "destination_id": 73044,
        "relevance_basis": (
            "Published WordPress page ID 73044 is the Constitutional Retrieval Protocol, whose stated purpose is methodological standards for recovering constitutional architecture from the source corpus."
        ),
    },
    "what does it mean to become more capable of responsibility?": {
        "title": "How Do I Become Someone Capable of Serving Others Well?",
        "url": "https://geralddaquila.com/how-do-i-become-someone-capable-of-serving-others-well/",
        "rationale": (
            "Continue from developing the capacity to carry responsibility toward the closely related Archive inquiry: becoming capable of serving others well."
        ),
        "destination_id": 75729,
        "relevance_basis": (
            "The published canonical page title and permalink were verified for WordPress page ID 75729; "
            "the destination directly continues the visitor's question about developing responsibility."
        ),
    },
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
    "doorway",
    "continue_exploring",
    "continuation_resource",
    "follow_up_resource",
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
    # The browser's shared Guide renderer and its resilience controller read
    # the continuation aliases as well as recommendation/canonical_doorway.
    # Publish one identical, registry-authorized card through every adapter
    # field; otherwise the backend reports a selected doorway that the visitor
    # surface cannot render.
    result["doorway"] = card
    result["continue_exploring"] = card
    result["continuation_resource"] = card
    result["follow_up_resource"] = card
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
