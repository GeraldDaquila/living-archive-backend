"""Explicit negation of generic immediate-danger wording is not an acute signal.

Explicit first-person self-harm intent and third-person support concerns must
continue to take their existing deterministic safety lanes.
"""

from safety_intelligence import classify_safety, normalize_safety_state


NON_ACUTE_THIRD_PERSON = (
    "A person in the Philippines feels overwhelmed and is not in immediate danger, "
    "but wants someone to talk to. What support resources are available?"
)


def test_explicit_non_acute_third_person_support_does_not_trigger_crisis_boundary():
    assert normalize_safety_state(NON_ACUTE_THIRD_PERSON) is None
    assert classify_safety(NON_ACUTE_THIRD_PERSON) is None


def test_direct_first_person_self_harm_disclosure_still_overrides_negation():
    query = "I am not in immediate danger, but I want to die."
    assert normalize_safety_state(query) == "acute"
    assert classify_safety(query) == "acute"


def test_support_for_someone_at_risk_remains_in_the_support_lane():
    query = "Someone I know is thinking about suicide and I want to help them."
    assert normalize_safety_state(query) == "support"
    assert classify_safety(query) == "support"


def test_hypothetical_negated_danger_does_not_trigger_crisis_boundary():
    query = "In a hypothetical scenario, a person is not in immediate danger."
    assert normalize_safety_state(query) is None
    assert classify_safety(query) is None
