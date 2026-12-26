"""Regressions for bounded institutional-power task completion."""
from guide_institutional_power_task_contract import (
    classify_institutional_power_task,
    enforce_institutional_power_task_completion,
    response_completes_institutional_power_task,
)
from general_guide_composition import apply_terminal_response_contract

GENERIC = "A useful starting point is to define the issue and compare possible approaches."


def test_power_effect_question_is_classified_and_recovered():
    q = "Why does power change people, and what can institutions do to limit that effect?"
    assert classify_institutional_power_task(q) == "power_effects_on_people"
    result = enforce_institutional_power_task_completion(q, {"response": GENERIC})
    assert response_completes_institutional_power_task("power_effects_on_people", result["response"])
    assert "feedback environment" in result["response"]
    assert result["institutional_power_task_completion"]["gold_star_certified"] is False


def test_institutional_safeguard_question_is_classified_and_recovered():
    q = "What safeguards can institutions use to constrain power?"
    assert classify_institutional_power_task(q) == "institutional_power_safeguards"
    result = enforce_institutional_power_task_completion(q, {"response": GENERIC})
    assert response_completes_institutional_power_task("institutional_power_safeguards", result["response"])
    assert "independent audit" in result["response"]
    assert "appeal" in result["response"]


def test_terminal_boundary_repairs_generic_answer_and_preserves_metadata():
    q = "Why does power change people, and what can institutions do to limit that effect?"
    result = apply_terminal_response_contract(q, {
        "ok": True, "response": GENERIC, "provider": "test-provider",
        "doorway": {"title": "Institutional Cornerstones"},
    })
    assert result["institutional_power_task_completion"]["task"] == "power_effects_on_people"
    assert result["provider"] == "test-provider"
    assert result["doorway"]["title"] == "Institutional Cornerstones"
    assert "feedback environment" in result["response"]


def test_complete_answer_is_preserved():
    q = "What safeguards can institutions use to constrain power?"
    complete = (
        "Use written mandates and limits on delegated authority, separation of approval and "
        "review, recorded decisions and reasons, conflict disclosure and recusal, independent "
        "audit, and appeal with remedy and corrective action."
    )
    result = enforce_institutional_power_task_completion(q, {"response": complete})
    assert result["response"] == complete
    assert "institutional_power_task_completion" not in result


def test_unrelated_questions_are_not_captured():
    result = enforce_institutional_power_task_completion(
        "What is the meaning of stewardship?", {"response": GENERIC}
    )
    assert result["response"] == GENERIC
    assert "institutional_power_task_completion" not in result


def test_generic_candidate_does_not_pass_either_task_contract():
    assert not response_completes_institutional_power_task("power_effects_on_people", GENERIC)
    assert not response_completes_institutional_power_task("institutional_power_safeguards", GENERIC)
