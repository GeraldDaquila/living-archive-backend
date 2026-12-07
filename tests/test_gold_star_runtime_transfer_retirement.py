"""Regression contract for ALE retirement and exact Gold Star baseline serving."""

from general_guide_gold_standards import resolve_exact_gold_standard
from gold_star_lessons import select_lesson_candidates


QUESTION = "How should a person act when they cannot model the whole system?"


def test_approved_whole_system_gold_star_is_served_as_exact_query_baseline():
    standard = resolve_exact_gold_standard(QUESTION)
    assert standard is not None
    assert standard["benchmark_id"] == (
        "general-guide-act-responsibly-without-whole-system-model-2026-12-06"
    )
    assert standard["expected_response"].startswith(
        "When a person cannot model the whole system, the most reliable approach"
    )
    assert "In short: act on what you can affect" in standard["expected_response"]
    assert standard["forbids_doorway"] is True


def test_retired_ale_does_not_retrieve_cross_question_guidance():
    candidates = select_lesson_candidates(
        "How can I act responsibly when I do not understand the whole system?"
    )
    assert candidates == []


def test_exact_baseline_does_not_reactivate_cross_question_transfer():
    candidates = select_lesson_candidates(QUESTION)
    assert candidates == []
