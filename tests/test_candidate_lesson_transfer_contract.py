from candidate_lesson_transfer_contract import (
    build_candidate_lesson_transfer_recovery,
    contract_snapshot,
    is_candidate_lesson_transfer_question,
)
from deterministic_answer_recovery import compose_task_specific_recovery


QUESTION = (
    "A candidate lesson passes its original test question but fails on unfamiliar "
    "questions in the same reasoning family. How should USE interpret the result "
    "and decide what happens next?"
)


def test_candidate_lesson_same_family_transfer_failure_is_recognized():
    assert is_candidate_lesson_transfer_question(QUESTION)


def test_unfamiliar_same_family_variants_are_recognized_across_surface_changes():
    variants = (
        "The candidate lesson solved its seed item correctly, but it does not generalize to novel questions in the same reasoning family. What should happen?",
        "A lesson candidate succeeds on the initial test question but cannot transfer to unseen prompts testing the same reasoning operation.",
    )
    assert all(is_candidate_lesson_transfer_question(q) for q in variants)


def test_unrelated_question_does_not_enter_candidate_lesson_transfer_contract():
    assert not is_candidate_lesson_transfer_question(
        "A candidate lesson passes its original test question. What is the next milestone?"
    )


def test_recovery_distinguishes_seed_success_from_transfer_mastery():
    response = build_candidate_lesson_transfer_recovery().casefold()
    for phrase in (
        "item-level success",
        "failed transfer",
        "same reasoning family",
        "keep the candidate unapproved",
        "held-out set",
        "adjacent-family negative controls",
        "explicit approval",
    ):
        assert phrase in response


def test_task_specific_recovery_routes_the_exact_question():
    result = compose_task_specific_recovery(QUESTION)
    assert result["recovery_id"] == "task_candidate_lesson_transfer_generalization"
    assert "failed transfer" in result["response"].casefold()


def test_contract_never_auto_elevates_a_candidate():
    snapshot = contract_snapshot()
    assert snapshot["automatic_gold_star_elevation"] is False
    assert snapshot["explicit_approval_required"] is True


def test_provider_exhaustion_recovery_returns_the_substantive_transfer_rule():
    from deterministic_answer_recovery import compose_recovery

    response = compose_recovery(QUESTION)
    assert "failed transfer" in response.casefold()
    assert "held-out set" in response.casefold()
    assert "explicit approval" in response.casefold()


def test_candidate_lesson_transfer_is_registered_for_deterministic_recovery():
    from deterministic_answer_recovery import has_registered_recovery

    assert has_registered_recovery(QUESTION)
