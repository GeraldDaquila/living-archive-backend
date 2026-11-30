"""Regression tests for narrative discernment and its substantive successor."""
import json
from pathlib import Path

from narrative_discernment_contract import (
    is_narrative_discernment_question,
    evaluate_narrative_discernment_response,
    build_narrative_discernment_recovery,
)

FIXTURES = Path(__file__).parent / "fixtures"
ORIGINAL = json.loads((FIXTURES / "general-guide-narratives-hope-agency-meaning-critical-thought-nearmiss-2026-11-30.json").read_text(encoding="utf-8"))
FOLLOWUP = json.loads((FIXTURES / "general-guide-narratives-hope-agency-meaning-critical-thought-nearmiss-2026-11-30-followup.json").read_text(encoding="utf-8"))
CANDIDATE = json.loads((FIXTURES / "general-guide-narratives-hope-agency-meaning-critical-thought-2026-11-30-candidate.json").read_text(encoding="utf-8"))


def test_both_observed_visitor_responses_are_preserved_as_immutable_nearmisses():
    assert ORIGINAL["disposition"] == "IMMUTABLE_NEAR_MISS"
    assert FOLLOWUP["disposition"] == "IMMUTABLE_NEAR_MISS"
    first = evaluate_narrative_discernment_response(ORIGINAL["question"], ORIGINAL["observed_response"])
    second = evaluate_narrative_discernment_response(FOLLOWUP["question"], FOLLOWUP["observed_response"])
    assert first["passed"] is False
    assert second["passed"] is False
    assert "language_integrity" in first["missing"]
    assert "complete_terminal_clause" in first["missing"]
    assert "model_synthesis_explained" in second["missing"]
    assert "agency_made_operational_without_blame" in second["missing"]
    assert "tradition_and_genre_nuance" in second["missing"]


def test_approved_successor_is_structurally_complete_and_matches_the_terminal_recovery():
    recovery = build_narrative_discernment_recovery()
    report = evaluate_narrative_discernment_response(FOLLOWUP["question"], recovery)
    assert report["applies"] is True
    assert report["passed"] is True, report["missing"]
    assert report["missing"] == []
    assert CANDIDATE["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert CANDIDATE["explicit_user_elevation_approval"] is True
    assert CANDIDATE["expected_response"] == recovery
    assert CANDIDATE["doorway_status"] == "VERIFIED"
    assert CANDIDATE["expected_doorway"]["wordpress_post_id"] == 58083
    assert CANDIDATE["runtime_transfer"] is False
    assert CANDIDATE["successor_state"] == "USER_APPROVED_GOLD_STANDARD"


def test_question_family_is_narrow_and_does_not_capture_adjacent_topics():
    assert is_narrative_discernment_question(FOLLOWUP["question"])
    assert not is_narrative_discernment_question("What is narrative transportation?")
    assert not is_narrative_discernment_question("How can a story create meaning without discussing hope or agency?")


def test_terminal_boundary_replaces_structurally_incomplete_answer_and_syncs_aliases():
    import general_guide_composition as guide

    payload = guide.apply_terminal_response_contract(
        FOLLOWUP["question"],
        {
            "response": FOLLOWUP["observed_response"],
            "answer": FOLLOWUP["observed_response"],
            "navigation_suppressed_by_task_contract": True,
            "doorway_decision": "omit",
        },
    )
    report = evaluate_narrative_discernment_response(FOLLOWUP["question"], payload["response"])
    assert report["passed"] is True, report["missing"]
    assert payload["response"] == payload["answer"] == build_narrative_discernment_recovery()
    assert payload["narrative_discernment_gate"]["status"] == "deterministic_recovery_applied"
    assert payload["narrative_discernment_gate"]["recovery_validated"] is True


def test_valid_but_complete_response_is_not_rewritten():
    recovery = build_narrative_discernment_recovery()
    report = evaluate_narrative_discernment_response(FOLLOWUP["question"], recovery)
    assert report["passed"] is True


def test_safety_interrupt_payload_identity_is_preserved():
    import general_guide_composition as guide

    payload = {"intent": "SAFETY_INTERRUPT", "response": FOLLOWUP["observed_response"]}
    assert guide.apply_terminal_response_contract("safety", payload) is payload
