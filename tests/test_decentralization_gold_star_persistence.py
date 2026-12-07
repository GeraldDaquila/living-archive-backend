"""Regression lock for the owner-approved decentralization/accountability Gold Star."""
import json
from pathlib import Path

from general_guide_gold_standards import resolve_exact_gold_standard

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs" / "qa" / "gold_standard_registry.json"
BENCHMARK_ID = "general-guide-decentralization-stewardship-accountability-gold-star-2026-12-07"
QUESTION = "When can decentralization improve stewardship, and when can it weaken accountability?"


def _approved_record():
    payload = json.loads(REGISTRY.read_text(encoding="utf-8"))
    matches = [record for record in payload["records"] if record.get("benchmark_id") == BENCHMARK_ID]
    assert len(matches) == 1, "Approved Gold Star must remain exactly one canonical registry record."
    return matches[0]


def test_original_approved_gold_star_is_persisted_and_exact_answer_authorized():
    record = _approved_record()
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
    assert capabilities["exact_answer_authority"] is True
    assert capabilities["active_quality_contributor"] is False
    assert capabilities["deterministic_fallback_eligible"] is False
    assert capabilities["exact_question_only_serving"] is True
    assert record["runtime_exact_query_authority"] is True


def test_runtime_resolver_returns_the_same_frozen_answer_verbatim():
    record = _approved_record()
    resolved = resolve_exact_gold_standard(QUESTION)
    assert resolved is not None, "Approved exact-question authority must reach runtime resolver."
    assert resolved["benchmark_id"] == BENCHMARK_ID
    assert resolved["expected_response"] == record["expected_response"]


def test_gold_star_answer_does_not_transfer_to_a_nearby_question():
    assert resolve_exact_gold_standard(
        "When does decentralization improve governance and responsibility?"
    ) is None
