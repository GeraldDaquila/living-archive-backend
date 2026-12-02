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



def test_gold_star_matrix_covers_five_unfamiliar_same_family_paraphrases():
    cases = (
        "A candidate lesson answers the original question correctly but fails unfamiliar prompts in the same reasoning family.",
        "The lesson candidate solved its initial test item, but does not generalize to unseen items in the same family.",
        "A candidate exemplar passed the seed question and cannot transfer to novel questions from the same reasoning family.",
        "The candidate lesson succeeds on its original item, yet it fails held-out questions that test the same reasoning family.",
        "A candidate lesson answers the initial question correctly, but fails on different unfamiliar questions in the same reasoning family.",
    )
    assert all(is_candidate_lesson_transfer_question(case) for case in cases)
    response = build_candidate_lesson_transfer_recovery().casefold()
    assert "at least five held-out same-family cases" in response
    assert "at least a 90% pass rate" in response
    assert "at least two boundary cases" in response
    assert "at least three adjacent-family negative controls" in response
    assert "does not itself approve or register the award" in response


def test_gold_star_matrix_rejects_two_boundary_cases():
    cases = (
        "A candidate lesson passes its original test question. What should happen next?",
        "A candidate lesson passes its seed question but fails unfamiliar questions in a different reasoning family.",
    )
    assert all(not is_candidate_lesson_transfer_question(case) for case in cases)


def test_gold_star_matrix_rejects_three_adjacent_family_negative_controls():
    cases = (
        "A candidate lesson passes its original test question but fails unfamiliar questions in an adjacent reasoning family.",
        "A candidate lesson succeeds on its seed item but fails novel examples about a different topic.",
        "A candidate lesson passes its original question and struggles with adjacent-family negative controls.",
    )
    assert all(not is_candidate_lesson_transfer_question(case) for case in cases)
