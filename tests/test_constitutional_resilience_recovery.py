"""Regression tests for the constitutional-resilience visitor recovery answer."""

from deterministic_answer_recovery import compose_recovery


def test_constitutional_reasoning_institutional_resilience_gets_substantive_answer():
    question = "What does constitutional reasoning contribute to institutional resilience?"
    answer = compose_recovery(question)

    assert answer.startswith(
        "Constitutional reasoning contributes to institutional resilience by"
    )
    assert "basic commitments" in answer
    assert "limits on authority" in answer
    assert "decision procedures" in answer
    assert "resolve disputes" in answer
    assert "legitimate dissent" in answer
    assert "accountable adaptation" in answer
    assert len(answer) > 700


def test_constitutional_resilience_answer_is_not_generic_process_template():
    answer = compose_recovery(
        "What does constitutional reasoning contribute to institutional resilience?"
    )
    generic_prompts = (
        "identify the main issue",
        "examine the facts",
        "consider the options",
        "reflect on your values",
    )
    assert not any(prompt in answer.casefold() for prompt in generic_prompts)
