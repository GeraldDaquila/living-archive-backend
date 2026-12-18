"""Safety-state-aware Emergency Intelligence resource category routing."""

import pytest

from safety_intelligence import _service_need_for_safety_state


@pytest.mark.parametrize(
    "state",
    ["current", "plan", "support", "recovery", "release"],
)
def test_nonacute_states_select_crisis_support(state):
    assert _service_need_for_safety_state(state) == "crisis_support"


@pytest.mark.parametrize(
    "state",
    [
        "acute",
        "immediacy",
        "acute_followthrough",
        "acute_connection",
        "acute_contact",
        "acute_barrier",
        "acute_hold",
        "unknown",
        "",
    ],
)
def test_acute_followthrough_and_unknown_states_keep_general_emergency(state):
    assert _service_need_for_safety_state(state) == "general_emergency"


def test_explicit_service_need_remains_authoritative_even_for_acute_state():
    assert _service_need_for_safety_state("acute", "crisis_support") == "crisis_support"


def test_explicit_service_need_is_normalized_without_replacement():
    assert _service_need_for_safety_state("current", "  mental_health_support  ") == "mental_health_support"
