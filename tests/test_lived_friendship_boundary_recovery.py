from lived_friendship_boundary_recovery import (
    build_lived_friendship_boundary_recovery,
    is_lived_friendship_boundary_question,
)


def test_friendship_boundary_question_is_recognized():
    assert is_lived_friendship_boundary_question(
        "I am struggling with a friendship where I want to be understood but also need boundaries."
    )


def test_fear_of_conversation_is_recognized():
    assert is_lived_friendship_boundary_question(
        "I keep putting off a conversation with a friend because I am afraid it will change the friendship."
    )


def test_unrelated_archive_lookup_is_not_recognized():
    assert not is_lived_friendship_boundary_question(
        "Can you find an article in the Living Archive about friendship and boundaries?"
    )


def test_recovery_is_substantive_non_prescriptive_and_source_honest():
    answer = build_lived_friendship_boundary_recovery(
        "I am struggling with a friendship where I want to be understood but also need boundaries."
    )
    assert answer
    assert "if it feels safe and worthwhile" in answer.casefold()
    assert "a boundary is about the action you can take" in answer.casefold()
    assert "cannot be predicted from your fear alone" in answer.casefold()
    assert "What is the recurring moment" in answer


def test_non_friendship_question_has_no_recovery():
    assert build_lived_friendship_boundary_recovery(
        "How do I set boundaries at work?"
    ) is None
