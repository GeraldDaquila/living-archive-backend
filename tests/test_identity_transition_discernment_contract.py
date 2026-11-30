"""Regression tests for the identity-transition discernment contract."""
from identity_transition_discernment_contract import (
    is_identity_transition_question,
    evaluate_identity_transition_response,
    build_identity_transition_recovery,
)


QUESTION = "What threshold am I standing at, and what part of my former identity is ready to be released?"


def test_screenshot_question_is_recognized_as_identity_transition_not_soul_direction():
    assert is_identity_transition_question(QUESTION)


def test_recovery_distinguishes_exhaustion_growth_continuity_and_reversible_action():
    answer = build_identity_transition_recovery()
    report = evaluate_identity_transition_response(QUESTION, answer)
    assert report["applies"] is True
    assert report["passed"] is True
    assert report["missing"] == []


def test_original_screenshot_near_miss_fails_the_new_contract():
    from pathlib import Path
    import json

    fixture = Path(__file__).parent / "fixtures" / "general-guide-identity-transition-nearmiss-2026-11-30.json"
    original = json.loads(fixture.read_text(encoding="utf-8"))["response"]
    report = evaluate_identity_transition_response(QUESTION, original)
    assert report["passed"] is False
    assert "release_not_confused_with_exhaustion" in report["missing"]
    assert "bounded_reversible_experiment" in report["missing"]


def test_adjacent_questions_do_not_trigger_from_identity_keyword_alone():
    assert not is_identity_transition_question("How does identity change during adolescence?")
    assert not is_identity_transition_question("What part of my former identity should I release?")
    assert not is_identity_transition_question("What threshold am I standing at in this project?")


def test_recovery_preserves_agency_and_does_not_claim_to_identify_the_release():
    answer = build_identity_transition_recovery()
    assert "I cannot know" in answer
    assert "Your judgment remains yours" in answer
    assert "not Archive doctrine" in answer
