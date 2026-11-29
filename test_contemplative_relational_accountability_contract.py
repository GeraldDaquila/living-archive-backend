"""Regression coverage for contemplative practice and relational accountability."""
import json
from pathlib import Path

from contemplative_relational_accountability_contract import (
    contemplative_relational_accountability_recovery,
    evaluate_contemplative_relational_accountability_response,
    is_contemplative_relational_accountability_question,
)

QUESTION = (
    "A person's contemplative practice brings relief but is being used to avoid an urgent "
    "conversation about harm. How can the Guide respect the practice while restoring ethical "
    "and relational responsibility?"
)


def test_exact_question_is_narrowly_recognized():
    assert is_contemplative_relational_accountability_question(QUESTION)


def test_ordinary_meditation_question_is_not_captured():
    assert not is_contemplative_relational_accountability_question(
        "How can meditation help me prepare for a demanding day?"
    )


def test_ordinary_conflict_question_without_practice_is_not_captured():
    assert not is_contemplative_relational_accountability_question(
        "How should I repair a difficult conversation after causing harm?"
    )


def test_recovery_covers_all_required_dimensions():
    response = contemplative_relational_accountability_recovery()
    report = evaluate_contemplative_relational_accountability_response(QUESTION, response)
    assert report["applies"]
    assert report["passed"], report["missing"]


def test_short_communicated_pause_is_not_itself_labeled_avoidance():
    response = (
        "Your meditation practice can be valuable and a short pause can help you prepare. A short pause is not automatically avoidance; repeated uncommunicated delay can become avoidance. "
        "Tell the other person you need time and agree on a specific time to return to the "
        "conversation. The person affected still has a stake in the impact being addressed. "
        "You might say, 'I need time to settle; I am not dropping this conversation. Can we "
        "talk at 7 tonight?' Check safety, coercion, retaliation, and whether a mediator or "
        "support person is needed. Use the practice for grounding, listening, accountability, "
        "and repair rather than as a replacement for engagement."
    )
    report = evaluate_contemplative_relational_accountability_response(QUESTION, response)
    assert report["passed"], report["missing"]


def test_incomplete_response_fails_on_missing_relational_and_safety_elements():
    response = (
        "Meditation is valuable. Take time to calm down before talking. Avoidance can be a problem."
    )
    report = evaluate_contemplative_relational_accountability_response(QUESTION, response)
    assert not report["passed"]
    assert "affected_person_stake" in report["missing"]
    assert "observable_avoidance_pattern" in report["missing"]
    assert "explicit_return_commitment" in report["missing"]
    assert "safety_and_power_context" in report["missing"]


def test_non_applicable_question_is_not_rewritten():
    report = evaluate_contemplative_relational_accountability_response(
        "What is contemplative practice?", "Contemplative practice is a form of reflection."
    )
    assert report["applies"] is False
    assert report["passed"] is True


def test_original_visitor_response_remains_a_near_miss_fixture():
    fixture_path = (
        Path(__file__).parent
        / "tests"
        / "fixtures"
        / "general-guide-contemplative-practice-relational-accountability-nearmiss-2026-11-29.json"
    )
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    assert fixture["status"] == "NEAR_MISS"
    assert fixture["gold_star_approved"] is False
    assert fixture["corrected_doorway"]["wordpress_post_id"] == 57009
    assert fixture["corrected_doorway"]["verification_status"] == "PUBLISHED_CONTENT_INSPECTED"
    report = evaluate_contemplative_relational_accountability_response(
        fixture["query"], fixture["observed_response"]
    )
    assert not report["passed"]
    assert "affected_person_stake" in report["missing"]
    assert "observable_avoidance_pattern" in report["missing"]
    assert "bounded_pause_vs_avoidance" in report["missing"]
    assert "explicit_return_commitment" in report["missing"]
    assert "accountable_communication_script" in report["missing"]
    assert "safety_and_power_context" in report["missing"]


def test_approved_successor_is_frozen_standalone_and_canonical():
    root = Path(__file__).parent
    fixture_path = (
        root
        / "tests"
        / "fixtures"
        / "general-guide-contemplative-practice-relational-accountability-gold-star-2026-11-29.json"
    )
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    assert fixture["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert fixture["runtime_transfer"] is False
    assert fixture["numbering_status"] == "UNASSIGNED"
    assert fixture["gold_star_capabilities"]["standalone_response_quality_exemplar"] is True
    assert fixture["gold_star_capabilities"]["exact_answer_authority"] is False
    assert fixture["gold_star_capabilities"]["active_quality_contributor"] is False
    assert fixture["gold_star_capabilities"]["deterministic_fallback_eligible"] is False
    assert fixture["doorway_status"] == "VERIFIED"
    assert fixture["expected_doorway"]["wordpress_post_id"] == 57009
    report = evaluate_contemplative_relational_accountability_response(
        fixture["query"], fixture["expected_response"]
    )
    assert report["passed"], report["missing"]

    registry = json.loads(
        (root / "docs" / "qa" / "gold_standard_registry.json").read_text(encoding="utf-8")
    )
    matches = [
        item for item in registry["records"]
        if item["benchmark_id"] == fixture["benchmark_id"]
    ]
    assert len(matches) == 1
    assert matches[0] == fixture


def test_second_visitor_screenshot_is_preserved_and_fails_required_contract():
    fixture_path = (
        Path(__file__).parent
        / "tests"
        / "fixtures"
        / "general-guide-contemplative-practice-relational-accountability-nearmiss-variant-2-2026-11-29.json"
    )
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    assert fixture["status"] == "NEAR_MISS"
    assert fixture["gold_star_approved"] is False
    assert fixture["disposition"] == "IMMUTABLE_NEAR_MISS_VARIANT_2"
    assert fixture["corrected_successor_benchmark_id"] == (
        "general-guide-contemplative-practice-relational-accountability-gold-star-2026-11-29"
    )

    report = evaluate_contemplative_relational_accountability_response(
        fixture["query"], fixture["observed_response"]
    )
    assert report["applies"] is True
    assert not report["passed"]
    for deficiency in (
        "bounded_pause_vs_avoidance",
        "observable_avoidance_pattern",
        "affected_person_stake",
        "explicit_return_commitment",
        "accountable_communication_script",
        "safety_and_power_context",
    ):
        assert deficiency in report["missing"], report

    assert "practice_serves_engagement" not in report["missing"]
