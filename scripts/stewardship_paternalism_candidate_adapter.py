"""Evaluation-only projection of an inactive adaptive-learning candidate.

This module is deliberately not imported by production composition. An isolated
capture runner may use it to construct the same bounded structural-guidance
shape consumed by the Guide composer. It grants no registry membership,
activation, exact-answer authority, fallback, or doorway capability.
"""
from __future__ import annotations

from typing import Any, Mapping

CANDIDATE_ID = "stewardship_without_paternalism_accountable_agency_v1"
AUTHORITY_MODE = "structural_guidance_only"


def build_evaluation_only_contribution(
    candidate: Mapping[str, Any], *, query: str, case_id: str, arm: str
) -> dict[str, Any] | None:
    """Return a single-candidate payload only for a declared treatment case."""
    if str(arm or "").strip().casefold() != "treatment":
        return None
    if str(candidate.get("candidate_id") or "") != CANDIDATE_ID:
        raise ValueError("Unexpected candidate identity.")
    if candidate.get("state") != "CANDIDATE_NOT_ACTIVE":
        raise ValueError("Evaluation adapter accepts only the inactive candidate state.")
    if candidate.get("prohibited_capabilities", {}).get("exact_answer_authority") is not False:
        raise ValueError("Candidate exact-answer authority must remain disabled.")
    if candidate.get("prohibited_capabilities", {}).get("active_quality_contribution") is not False:
        raise ValueError("Candidate active quality contribution must remain disabled.")
    if candidate.get("prohibited_capabilities", {}).get("deterministic_fallback_eligibility") is not False:
        raise ValueError("Candidate deterministic fallback must remain disabled.")
    if candidate.get("prohibited_capabilities", {}).get("doorway_transfer") is not False:
        raise ValueError("Candidate doorway transfer must remain disabled.")
    clean_query = str(query or "").strip()
    clean_case_id = str(case_id or "").strip()
    discipline = str(candidate.get("proposed_transferable_discipline") or "").strip()
    boundary = " ".join(str(item).strip() for item in candidate.get("abstention_and_boundary_rules", []) if str(item).strip())
    if not clean_query or not clean_case_id or not discipline or not boundary:
        raise ValueError("Candidate, query, case identity, and boundary are required.")

    item = {
        "benchmark_id": CANDIDATE_ID,
        "score": None,
        "exact": False,
        "match_basis": "explicit_pre_registered_evaluation_case",
        "role": "evaluation_only_treatment",
        "activation_condition": (
            "Only this pre-registered held-out evaluation case; not a production selector."
        ),
        "role_rationale": "Candidate-specific matched-pair evaluation; no active registry admission.",
        "query": clean_query,
        "known_theme": str(candidate.get("reasoning_family") or ""),
        "reasoning_family": str(candidate.get("reasoning_family") or ""),
        "discipline": discipline,
        "abstention_boundary": boundary,
        "evaluation_case_id": clean_case_id,
    }
    return {
        "benchmark_id": CANDIDATE_ID,
        "reasoning_family": item["reasoning_family"],
        "discipline": discipline,
        "abstention_boundary": boundary,
        "score": None,
        "exact": False,
        "authority_mode": AUTHORITY_MODE,
        "evaluation_only": True,
        "candidates": [item],
    }
