"""Tests for the narrative hope/agency/meaning integrity contract."""
import json
from pathlib import Path

from narrative_discernment_contract import (
    is_narrative_discernment_question,
    evaluate_narrative_discernment_response,
    build_narrative_discernment_recovery,
)

FIXTURE = json.loads(
    (
        Path(__file__).parent
        / "fixtures"
        / "general-guide-narratives-hope-agency-meaning-critical-thought-nearmiss-2026-11-30.json"
    ).read_text(encoding="utf-8")
)


def test_exact_visitor_nearmiss_is_preserved_and_fails_integrity_contract():
    assert FIXTURE["disposition"] == "IMMUTABLE_NEAR_MISS"
    report = evaluate_narrative_discernment_response(
        FIXTURE["question"], FIXTURE["observed_response"]
    )
    assert report["applies"] is True
    assert report["passed"] is False
    assert "language_integrity" in report["missing"]
    assert "complete_terminal_clause" in report["missing"]
    assert "inquiry_welcomed" in report["missing"]


def test_deterministic_recovery_delivers_all_four_dimensions_and_preserves_discernment():
    recovery = build_narrative_discernment_recovery()
    report = evaluate_narrative_discernment_response(FIXTURE["question"], recovery)
    assert report["applies"] is True
    assert report["passed"] is True
    assert report["missing"] == []


def test_question_family_is_narrow_and_does_not_capture_adjacent_topics():
    assert is_narrative_discernment_question(FIXTURE["question"])
    assert not is_narrative_discernment_question("What is narrative transportation?")
    assert not is_narrative_discernment_question(
        "How can a story create meaning without discussing hope or agency?"
    )


def test_valid_response_is_not_rewritten_or_overconstrained():
    answer = (
        "A narrative can offer hope as a possibility rather than a guarantee, and agency as "
        "the capacity to make meaningful choices. It can help people make meaning from experience "
        "while preserving critical thinking. It welcomes questions, evidence, disagreement, and "
        "revision; it does not demand unquestioning belief or treat doubt as disloyalty."
    )
    report = evaluate_narrative_discernment_response(FIXTURE["question"], answer)
    assert report["passed"] is True


def test_terminal_boundary_replaces_corrupted_nearmiss_and_syncs_answer_alias():
    import general_guide_composition as guide

    payload = guide.apply_terminal_response_contract(
        FIXTURE["question"],
        {
            "response": FIXTURE["observed_response"],
            "answer": FIXTURE["observed_response"],
            "navigation_suppressed_by_task_contract": True,
            "doorway_decision": "omit",
        },
    )
    report = evaluate_narrative_discernment_response(
        FIXTURE["question"], payload["response"]
    )
    assert report["passed"] is True
    assert payload["response"] == payload["answer"]
    assert payload["narrative_discernment_gate"]["status"] == "deterministic_recovery_applied"
    assert payload["narrative_discernment_gate"]["recovery_validated"] is True


def test_safety_interrupt_payload_identity_is_preserved():
    import general_guide_composition as guide

    payload = {
        "intent": "SAFETY_INTERRUPT",
        "response": FIXTURE["observed_response"],
    }
    assert guide.apply_terminal_response_contract("safety", payload) is payload
