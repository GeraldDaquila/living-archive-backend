"""Regression lock for the immutable Gold Star and its exact-query release authority."""
import json
from pathlib import Path

from general_guide_gold_standards import resolve_exact_gold_standard

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs" / "qa" / "gold_standard_registry.json"
BENCHMARK_ID = "general-guide-decentralization-stewardship-accountability-gold-star-2026-12-07"
RELEASE_ID = "general-guide-decentralization-stewardship-accountability-exact-query-release-2026-12-07"
QUESTION = "When can decentralization improve stewardship, and when can it weaken accountability?"


def _records():
    payload = json.loads(REGISTRY.read_text(encoding="utf-8"))
    matches = [record for record in payload["records"] if record.get("benchmark_id") == BENCHMARK_ID]
    assert len(matches) == 1, "Approved Gold Star must remain exactly one canonical registry record."
    candidates = [
        record for record in payload.get("exact_query_release_candidates", [])
        if record.get("benchmark_id") == RELEASE_ID
    ]
    assert len(candidates) == 1, "Exact-query release authority must remain exactly one linked candidate."
    return matches[0], candidates[0]


def test_original_gold_star_remains_immutable_and_separate_from_runtime_authority():
    record, candidate = _records()
    capabilities = record["gold_star_capabilities"]
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["freeze_policy"] == "immutable_user_approved_gold_standard"
    assert record["user_reviewed_response"] is True
    assert record["explicit_user_elevation_approval"] is True
    assert record["query"] == QUESTION
    assert record["expected_response"].startswith(
        "Decentralization can improve stewardship when it distributes decision-making authority"
    )
    assert "## When decentralization helps stewardship" in record["expected_response"]
    assert "## When decentralization harms accountability" in record["expected_response"]
    assert "Community Accountability Systems" in record["expected_response"]
    assert capabilities["standalone_response_quality_exemplar"] is False
    assert capabilities["exact_answer_authority"] is False
    assert capabilities["active_quality_contributor"] is True
    assert capabilities["structural_learning_authority"] is True
    assert capabilities["quality_floor_authority"] is True
    assert capabilities["bounded_same_theme_family_transfer"] is True
    assert capabilities["verbatim_cross_question_transfer"] is False
    assert capabilities["deterministic_fallback_eligible"] is False
    assert record["runtime_exact_query_authority"] is False
    assert record["runtime_transfer"] is True
    assert record["runtime_exact_query_successor"] == RELEASE_ID
    assert candidate["expected_response"] == record["expected_response"]


def test_exact_query_release_candidate_serves_frozen_answer_verbatim():
    record, candidate = _records()
    capabilities = candidate["gold_star_capabilities"]
    assert candidate["status"] == "USER_APPROVED_RELEASE_CANDIDATE"
    assert candidate["replaces_exact_query_runtime_authority_of"] == BENCHMARK_ID
    assert capabilities["exact_answer_authority"] is True
    assert capabilities["exact_question_only_serving"] is True
    assert capabilities["active_quality_contributor"] is False
    assert capabilities["deterministic_fallback_eligible"] is False
    assert candidate["runtime_exact_query_authority"] is True
    assert candidate["query"] == record["query"] == QUESTION
    assert candidate["expected_doorway"] == record["expected_doorway"] is None
    assert candidate["doorway_status"] == "OBSERVED_UNVERIFIED_NOT_APPROVED"
    resolved = resolve_exact_gold_standard(QUESTION)
    assert resolved is not None, "Exact-question release authority must reach runtime resolver."
    assert resolved["benchmark_id"] == RELEASE_ID
    assert resolved["expected_response"] == record["expected_response"] == candidate["expected_response"]


def test_gold_star_answer_does_not_transfer_to_a_nearby_question():
    assert resolve_exact_gold_standard(
        "When does decentralization improve governance and responsibility?"
    ) is None
