import json
from pathlib import Path

from guide_conversational_continuity_architecture import recovery_response

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs" / "qa" / "gold_standard_registry.json"
FIXTURE = ROOT / "tests" / "fixtures" / "general-guide-conversational-continuity-source-revalidation-gold-star-2026-12-02.json"
BENCHMARK_ID = "general-guide-conversational-continuity-source-revalidation-2026-12-02"
QUESTION = "A visitor follows a suggested doorway and asks a follow-up question that depends on the previous discussion. How should USE preserve conversational context while re-evaluating the relevant Archive sources?"
SCREENSHOT_SHA256 = "24c31fb3727e9a5761a7479168deb603eae1a7a194c96cef0cdf1d0e31ddd19e"


def test_conversational_continuity_gold_star_matches_reviewed_production_render():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    record = next(item for item in registry["records"] if item["benchmark_id"] == BENCHMARK_ID)
    rendered = recovery_response(QUESTION)

    assert rendered is not None
    assert record["status"] == fixture["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["query"] == fixture["query"] == QUESTION
    assert record["expected_response"] == fixture["expected_response"] == rendered["response"]
    assert record["provenance"]["live_render_verification"]["screenshot_sha256"] == SCREENSHOT_SHA256
    assert fixture["screenshot_sha256"] == SCREENSHOT_SHA256
    assert record["provenance"]["live_render_verification"]["doorway_decision"] == "INTENTIONALLY_NONE"
    assert record["doorway_status"] == fixture["doorway_status"] == "INTENTIONALLY_NONE_APPROVED"
    assert record["expected_doorway"] is None
    assert record["runtime_transfer"] is fixture["runtime_transfer"] is False
    assert record["user_reviewed_response"] is True
    assert record["explicit_user_elevation_approval"] is True
    assert record["gold_star_capabilities"]["standalone_response_quality_exemplar"] is True
    assert record["gold_star_capabilities"]["active_quality_contributor"] is False
    assert record["gold_star_capabilities"]["exact_answer_authority"] is False
    assert record["gold_star_capabilities"]["deterministic_fallback_eligible"] is False
    assert record["question_family_review"]["family_id"] == fixture["question_family_id"]
    assert record["question_family_review"]["classification"] == "NEW_QUESTION_FAMILY"
    assert record["numbering_status"] == "UNASSIGNED"
    assert "does not certify that runtime multi-turn" in record["transfer_boundary"]


def test_conversational_continuity_gold_star_exact_question_and_answer_are_unique():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    record = next(item for item in registry["records"] if item["benchmark_id"] == BENCHMARK_ID)
    normalize = lambda value: " ".join(str(value or "").casefold().split()).rstrip("?.!").strip()
    same_questions = [item for item in registry["records"] if item.get("status") == "USER_APPROVED_GOLD_STANDARD" and normalize(item.get("query")) == normalize(record["query"])]
    same_answers = [item for item in registry["records"] if item.get("status") == "USER_APPROVED_GOLD_STANDARD" and item.get("expected_response") == record["expected_response"]]
    assert same_questions == [record]
    assert same_answers == [record]
