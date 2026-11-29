"""Integration tests for prompt and terminal visitor-boundary enforcement."""
from general_guide_composition import (
    _build_general_guide_system_prompt,
    apply_terminal_response_contract,
)

QUESTION = (
    "A person's contemplative practice brings relief but is being used to avoid an urgent "
    "conversation about harm. How can the Guide respect the practice while restoring ethical "
    "and relational responsibility?"
)


def test_question_specific_provider_instruction_is_present():
    prompt = _build_general_guide_system_prompt(QUESTION)
    assert "CONTEMPLATIVE PRACTICE AND RELATIONAL ACCOUNTABILITY" in prompt
    assert "specific return time" in prompt
    assert "power asymmetry" in prompt
    assert "Do not demand immediate confrontation" in prompt


def test_terminal_contract_runs_even_when_navigation_is_suppressed():
    payload = {
        "response": "Meditation is valuable. Take time to calm down before talking.",
        "navigation_suppressed_by_task_contract": True,
        "doorway_omission_reason": "user_requested_no_further_reading",
    }
    result = apply_terminal_response_contract(QUESTION, payload)
    assert result["response"] != payload["response"]
    assert "I am not dropping this conversation" in result["response"]
    assert "person affected" in result["response"]
    assert "specific return time" in result["response"]
    assert "safety" in result["response"].casefold()
