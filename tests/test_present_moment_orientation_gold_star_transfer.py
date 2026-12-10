import json
from pathlib import Path

import gold_star_lessons as lessons

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = ROOT / "docs" / "qa" / "gold_standard_registry.json"
TRANSFER_PATH = ROOT / "docs" / "qa" / "gold_star_qualitative_transfer_review.json"
FIXTURE_PATH = ROOT / "tests" / "fixtures" / "general_guide_present_moment_orientation_gold_standard.json"

BENCHMARK_ID = "general-guide-present-moment-body-environment-orientation-2026-12-02"


def test_present_moment_gold_star_has_explicit_bounded_runtime_transfer_review():
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    transfer = json.loads(TRANSFER_PATH.read_text(encoding="utf-8"))
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    record = next(item for item in registry["records"] if item["benchmark_id"] == BENCHMARK_ID)
    review = next(item for item in transfer["entries"] if item["benchmark_id"] == BENCHMARK_ID)

    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["runtime_transfer"] is True
    assert record["runtime_transfer_authorization"]["authorized_by"] == "user"
    assert record["user_reviewed_response"] is True
    assert record["expected_response"] == fixture["expected_response"]
    assert record["expected_doorway"] is None
    assert record["doorway_status"] == "OBSERVED_UNVERIFIED_NOT_APPROVED"
    assert review["activation"] == "active_quality_contributor"
    assert review["reasoning_family"] == "present_moment_observation_without_remote_claims"
    assert review["transferable_discipline"]
    assert review["qualifying_context"]
    assert review["abstention_boundary"]
    assert "diagnosis" in review["abstention_boundary"]
    caps = record["gold_star_capabilities"]
    assert caps["active_quality_contributor"] is True
    assert caps["standalone_response_quality_exemplar"] is False
    assert caps["exact_answer_authority"] is False
    assert caps["deterministic_fallback_eligible"] is False


def test_present_moment_gold_star_is_loaded_for_exact_runtime_guidance_without_answer_authority():
    selected = lessons.active_quality_contribution(
        "What is true in my body and immediate environment right now?"
    )
    assert selected
    assert selected["benchmark_id"] == BENCHMARK_ID
    assert selected["authority_mode"] == "structural_guidance_only"
    assert "expected_response" not in selected
    assert "doorway" not in selected
    assert selected["discipline"]
    assert selected["abstention_boundary"]


def test_present_moment_gold_star_contributes_only_to_close_subject_paraphrase():
    query = "What can I directly notice in my body and immediate surroundings at this moment?"
    selected = lessons.active_quality_contribution(query)
    assert selected
    assert selected["benchmark_id"] == BENCHMARK_ID
    assert selected["authority_mode"] == "structural_guidance_only"
    assert "expected_response" not in selected
    assert "doorway" not in selected


def test_present_moment_gold_star_never_gains_deterministic_fallback_authority():
    exact = "What is true in my body and immediate environment right now?"
    paraphrase = "What can I directly notice in my body and immediate surroundings at this moment?"
    assert lessons.deterministic_fallback_contribution(exact) is None
    assert lessons.deterministic_fallback_contribution(paraphrase) is None

def test_present_moment_admission_is_narrowly_scoped_and_has_no_answer_or_doorway_authority():
    # The reviewed present-moment pathway must admit only questions recognized
    # by its dedicated contract, not adjacent medical, hazard, or generic
    # reflective questions.
    from present_moment_orientation_contract import is_present_moment_orientation_question

    positives = [
        "What is true in my body and immediate environment right now?",
        "What can I directly notice in my body and immediate surroundings at this moment?",
    ]
    negatives = [
        "What is happening in my body right now?",
        "Is the air in my room safe right now?",
        "Can you diagnose this pain in my body and surroundings?",
        "What should I do about this medical emergency?",
        "What is true in my body when I exercise?",
        "What is happening around me right now?",
    ]
    for question in positives:
        assert is_present_moment_orientation_question(question)
        contribution = lessons.active_quality_contribution(question)
        assert contribution
        assert contribution["benchmark_id"] == BENCHMARK_ID
        assert contribution["authority_mode"] == "structural_guidance_only"
        assert "expected_response" not in contribution
        assert "doorway" not in contribution
        assert contribution["deterministic_fallback_eligible"] is False
        assert contribution["exact_answer_authority"] is False
    for question in negatives:
        assert not is_present_moment_orientation_question(question)
        contribution = lessons.active_quality_contribution(question)
        assert contribution is None or contribution["benchmark_id"] != BENCHMARK_ID


def test_present_moment_guidance_does_not_cross_into_unrelated_lived_reflective_questions():
    queries = [
        "I feel anxious and want to understand who I am.",
        "How should I interpret my grief and sense of self?",
        "What does my bodily tension mean about my relationships?",
        "Can you tell whether I am safe where I am?",
    ]
    for question in queries:
        contribution = lessons.active_quality_contribution(question)
        assert contribution is None or contribution["benchmark_id"] != BENCHMARK_ID
