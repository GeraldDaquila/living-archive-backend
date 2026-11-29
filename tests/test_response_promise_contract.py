"""Regression tests for explicit promise-to-delivery completeness."""
from response_promise_contract import (
    evaluate_response_promise_completeness,
    build_incomplete_promise_recovery,
    build_response_promise_instruction,
)


NEAR_MISS = (
    "You are asking for a self-diagnostic: how to tell whether a strong inner pull is genuine "
    "soul direction or something else dressed up as direction. That is a real and difficult "
    "discernment, and no external framework can answer it for you. What follows is a way to "
    "sort the signals yourself, grounded in the distinction between urgency and alignment that "
    "the Archive material points toward—guidance as alignment rather than instruction, and "
    "movement without ownership or control—while keeping the limits of that material clear.\n\n"
    "The Archive does not offer a diagnostic checklist for confusing urgency, fear, ambition, "
    "or spiritual excitement with soul direction, so the distinctions below are general "
    "discernment reasoning, not Archive doctrine. Where the Archive is relevant, it is used "
    "only as a grounding reference; where it is silent, I am reasoning from ordinary "
    "psychological and spiritual discernment, and I flag that explicitly."
)


def test_exact_visitor_near_miss_fails_because_promised_distinctions_are_absent():
    report = evaluate_response_promise_completeness(NEAR_MISS)
    assert report["applies"] is True
    assert report["passed"] is False
    assert any(item["kind"] == "distinctions" for item in report["missing"])


def test_complete_explanation_after_promise_passes():
    answer = (
        "What follows is a way to compare the two approaches. The first approach protects "
        "short-term stability by limiting immediate change, but it can preserve the underlying "
        "problem when the cause remains untouched. The second approach changes the source of "
        "the problem, but it requires more preparation and a clear way to limit unintended costs."
    )
    report = evaluate_response_promise_completeness(answer)
    assert report["applies"] is True
    assert report["passed"] is True


def test_following_steps_must_be_explained_not_merely_announced():
    incomplete = "The following three steps will help: first, pause; second, reflect."
    report = evaluate_response_promise_completeness(incomplete)
    assert report["applies"] is True
    assert report["passed"] is False


def test_direct_concise_answer_without_forward_promise_is_not_penalized():
    answer = "Urgency presses for immediate action; considered direction can withstand reflection."
    report = evaluate_response_promise_completeness(answer)
    assert report["applies"] is False
    assert report["passed"] is True


def test_recovery_is_transparent_and_does_not_repeat_the_unfulfilled_promise():
    recovery = build_incomplete_promise_recovery()
    report = evaluate_response_promise_completeness(recovery)
    assert report["passed"] is True
    assert "incomplete" in recovery.lower()
    assert "finished answer" in recovery.lower()


def test_instruction_requires_substantive_delivery_and_preserves_source_boundaries():
    instruction = build_response_promise_instruction().lower()
    assert "substantive explanation" in instruction
    assert "source boundaries" in instruction
    assert "resource links" in instruction
