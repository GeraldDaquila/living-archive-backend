"""Final visitor-boundary regression for threshold/identity discernment."""

from threshold_identity_discernment_contract import build_threshold_identity_recovery
from general_guide_composition import apply_terminal_response_contract

QUESTION = "What threshold am I standing at, and what part of my former identity is ready to be released?"


def test_final_visitor_boundary_recovers_incomplete_answer_and_syncs_aliases():
    payload = {
        "response": "Your former identity is over. You must release it now.",
        "answer": "Your former identity is over. You must release it now.",
        "navigation_suppressed_by_task_contract": True,
        "doorway_decision": "omit",
    }
    result = apply_terminal_response_contract(QUESTION, payload)
    expected = build_threshold_identity_recovery()
    assert result["response"] == expected
    assert result["answer"] == expected
    assert result["threshold_identity_discernment_gate"]["status"] == "deterministic_recovery_applied"
    assert result["threshold_identity_discernment_gate"]["recovery_validated"] is True


def test_final_visitor_boundary_leaves_unrelated_question_unchanged():
    payload = {"response": "Your former identity is over. You must release it now."}
    result = apply_terminal_response_contract("How should a company manage a product release?", payload)
    assert result is payload
