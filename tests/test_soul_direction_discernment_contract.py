"""Regression tests for the soul-direction discernment question contract."""
from soul_direction_discernment_contract import (
    is_soul_direction_discernment_question,
    evaluate_soul_direction_discernment_response,
    build_soul_direction_discernment_recovery,
)


QUESTION = "Where am I confusing urgency, fear, ambition, or spiritual excitement with genuine soul direction?"


def test_exact_near_miss_question_is_recognized_as_its_own_question_family():
    assert is_soul_direction_discernment_question(QUESTION)


def test_recovery_delivers_each_signal_self_inquiry_process_and_source_boundary():
    answer = build_soul_direction_discernment_recovery()
    report = evaluate_soul_direction_discernment_response(QUESTION, answer)
    assert report["applies"] is True
    assert report["passed"] is True
    assert report["missing"] == []


def test_original_screenshot_response_fails_the_complete_question_contract():
    from pathlib import Path
    import json

    fixture = Path(__file__).parent / "fixtures" / "general-guide-urgency-fear-ambition-soul-direction-nearmiss-2026-11-29.json"
    original = json.loads(fixture.read_text(encoding="utf-8"))["response"]
    report = evaluate_soul_direction_discernment_response(QUESTION, original)
    assert report["passed"] is False
    assert "urgency_explained" in report["missing"]
    assert "reversible_process_delivered" in report["missing"]


def test_project_management_urgency_does_not_trigger_soul_direction_contract():
    assert not is_soul_direction_discernment_question(
        "How should a project manager handle urgency, fear, and ambition during a deadline?"
    )


def test_general_spiritual_excitement_question_does_not_trigger_without_direction_comparison():
    assert not is_soul_direction_discernment_question(
        "Why can spiritual excitement feel intense after a retreat?"
    )


def test_recovery_uses_real_paragraph_breaks_not_literal_escape_sequences():
    answer = build_soul_direction_discernment_recovery()
    assert "\n\n" in answer
    assert "\\n" not in answer


def test_terminal_boundary_normalizes_literal_escaped_paragraph_breaks():
    import general_guide_composition as guide

    escaped = "First paragraph.\\n\\nSecond paragraph."
    payload = guide.apply_terminal_response_contract(
        "What is photosynthesis?",
        {
            "response": escaped,
            "answer": escaped,
            "navigation_suppressed_by_task_contract": True,
            "doorway_decision": "omit",
        },
    )
    assert payload["response"] == "First paragraph.\n\nSecond paragraph."
    assert payload["answer"] == "First paragraph.\n\nSecond paragraph."
    assert "\\n" not in payload["response"]
