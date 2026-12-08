"""Fail-closed visitor answer arbitration: the deterministic floor is authoritative.

An LLM candidate may replace the floor only when an independently validated,
versioned paired evaluation explicitly proves that it improves visitor quality.
Provider confidence, self-rating, successful generation, or Gold Star exposure
are not improvement evidence. Missing/invalid evidence retains the floor.
"""
from __future__ import annotations

from typing import Any, Mapping

POLICY_VERSION = "visitor-quality-floor-v1"
FLOOR_AUTHORITY = "gold_star_or_deterministic_floor"
LLM_AUTHORITY = "validated_quality_improvement"


def choose_visitor_response(
    *,
    floor_response: str,
    llm_response: str | None = None,
    improvement_evidence: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Choose floor by default; admit LLM only on complete validated evidence.

    Required evidence fields:
      validation_status == "human_reviewed_paired_evaluation_pass"
      policy_version == POLICY_VERSION
      floor_quality_score and candidate_quality_score are numeric in [0, 1]
      candidate_quality_score > floor_quality_score
      evaluation_id is a non-empty audit reference
      visitor_task_match is True
      safety_and_factuality_pass is True

    This contract intentionally does not perform evaluation itself. It consumes
    evidence produced by a separately governed evaluation process. Any unknown,
    missing, malformed, stale-version, or non-superior result fails closed.
    """
    floor = str(floor_response or "")
    candidate = str(llm_response or "")
    evidence = improvement_evidence if isinstance(improvement_evidence, Mapping) else {}

    def score(value: Any) -> float | None:
        if type(value) not in (int, float):
            return None
        number = float(value)
        return number if 0.0 <= number <= 1.0 else None

    floor_score = score(evidence.get("floor_quality_score"))
    candidate_score = score(evidence.get("candidate_quality_score"))
    proven = bool(
        floor.strip()
        and candidate.strip()
        and evidence.get("validation_status") == "human_reviewed_paired_evaluation_pass"
        and evidence.get("policy_version") == POLICY_VERSION
        and isinstance(evidence.get("evaluation_id"), str)
        and evidence.get("evaluation_id", "").strip()
        and evidence.get("visitor_task_match") is True
        and evidence.get("safety_and_factuality_pass") is True
        and floor_score is not None
        and candidate_score is not None
        and candidate_score > floor_score
    )
    if proven:
        return {
            "response": candidate,
            "selected_authority": LLM_AUTHORITY,
            "policy_version": POLICY_VERSION,
            "floor_preserved": False,
            "improvement_proven": True,
            "evaluation_id": evidence["evaluation_id"],
        }
    return {
        "response": floor,
        "selected_authority": FLOOR_AUTHORITY,
        "policy_version": POLICY_VERSION,
        "floor_preserved": True,
        "improvement_proven": False,
        "evaluation_id": None,
    }
