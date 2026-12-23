"""Regression tests for practical-action responses to explicit how-to questions."""
from general_guide_composition import (
    _practical_application_recovery,
    apply_terminal_response_contract,
    has_observable_practical_actions,
    enforce_organizational_accountability_mechanism_candidate,
    has_organizational_accountability_mechanism_response,
    is_organizational_accountability_mechanism_question,
    is_practical_application_question,
)


TRUST_QUESTION = (
    "I understand the importance of trust, but what would I actually do "
    "differently in an organization trying to live by it?"
)
GENERIC_RESPONSE = (
    "Separate what is known from what is inferred, then ask which distinction "
    "or tension matters most. What detail or context would make this concrete?"
)


def test_observed_trust_question_is_classified_as_practical():
    assert is_practical_application_question(TRUST_QUESTION)


def test_practical_paraphrases_are_classified_without_topic_specific_routing():
    for query in (
        "How would we put fairness into practice in a team?",
        "What would our organization actually do differently to honor accountability?",
        "What does a culture of trust look like day to day?",
        "How can a group live by this principle?",
    ):
        assert is_practical_application_question(query)


def test_conceptual_questions_are_not_overclassified():
    for query in (
        "Why does trust matter in an organization?",
        "What does trust mean?",
        "Define organizational trust.",
    ):
        assert not is_practical_application_question(query)


def test_generic_reflection_does_not_satisfy_practical_contract():
    assert not has_observable_practical_actions(GENERIC_RESPONSE)


def test_deterministic_recovery_contains_observable_actions_and_focused_question():
    response = _practical_application_recovery()
    assert has_observable_practical_actions(response)
    normalized_response = response.casefold()
    assert "ask the people affected" in normalized_response
    assert "explain the reasons" in normalized_response
    assert "who is responsible" in normalized_response
    assert response.endswith("?")

def test_practical_mechanism_question_is_classified_and_receives_observable_actions():
    question = (
        "What practical mechanisms help organizations turn ethical commitments "
        "into accountable decisions?"
    )
    generic_recovery = (
        "The question can be approached by identifying the main issue and "
        "examining relevant facts. Where evidence is incomplete, say what remains open."
    )

    assert is_practical_application_question(question)
    assert is_organizational_accountability_mechanism_question(question)
    payload = apply_terminal_response_contract(
        question,
        {
            "ok": True,
            "response": generic_recovery,
            "processing": "visitor_quality_floor_arbitration",
            "response_provenance": {
                "class": "deterministic_recovery",
                "provider": "visitor_quality_floor_arbitration",
                "model": "deterministic-contract-recovery",
            },
        },
    )
    response = payload["response"]

    assert has_organizational_accountability_mechanism_response(response)
    assert has_observable_practical_actions(response)
    normalized_response = response.casefold()
    assert "ask the people affected" in normalized_response
    assert "explain the reasons" in normalized_response
    assert "who is responsible" in normalized_response



def test_accountability_recovery_updates_response_without_destroying_candidate_metadata():
    question = (
        "What practical mechanisms help organizations turn ethical commitments "
        "into accountable decisions?"
    )
    candidate = {
        "response": GENERIC_RESPONSE,
        "doorway_title": "Verified governance resource",
        "doorway_url": "https://geralddaquila.com/governance/",
        "provider": "test-provider",
        "model": "test-model",
    }

    result = enforce_organizational_accountability_mechanism_candidate(
        question, candidate
    )

    assert result is not candidate
    assert has_organizational_accountability_mechanism_response(result["response"])
    assert result["response_shape"] == "explanatory"
    assert result["doorway_title"] == candidate["doorway_title"]
    assert result["doorway_url"] == candidate["doorway_url"]
    assert result["provider"] == candidate["provider"]
    assert candidate["response"] == GENERIC_RESPONSE
