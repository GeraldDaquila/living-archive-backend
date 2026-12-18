"""Safety-state-aware Emergency Intelligence resource category routing."""

import pytest

import safety_intelligence
from safety_intelligence import (
    _emergency_intelligence_state_for_safety_state,
    _service_need_for_safety_state,
)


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

@pytest.mark.parametrize(
    "state",
    ["acute", "immediacy", "acute_followthrough", "acute_connection", "acute_contact", "acute_barrier", "acute_hold"],
)
def test_internal_acute_states_map_to_ei_acute_contract(state):
    assert _emergency_intelligence_state_for_safety_state(state) == "acute"


@pytest.mark.parametrize(
    "state",
    ["current", "plan", "support", "recovery", "release"],
)
def test_internal_nonacute_states_map_to_ei_amber_contract(state):
    assert _emergency_intelligence_state_for_safety_state(state) == "amber"


def test_unknown_internal_state_maps_to_ei_unknown_contract():
    assert _emergency_intelligence_state_for_safety_state("unrecognized") == "unknown"


def test_resolve_safety_sends_only_ei_contract_values_for_nonacute_state(monkeypatch):
    captured = {}

    monkeypatch.setattr(
        safety_intelligence,
        "_safety_stage_from_history",
        lambda history, question, fallback_state: "current",
    )

    def fake_request(**kwargs):
        captured.update(kwargs)
        return {}

    monkeypatch.setattr(safety_intelligence, "_request_emergency_intelligence", fake_request)
    monkeypatch.setattr(
        safety_intelligence,
        "_initial_deterministic_safety_response",
        lambda **kwargs: {"resolver_status": "test"},
    )

    safety_intelligence.resolve_safety(
        query="I am thinking about ending my life.",
        safety_state="current",
        country="PH",
    )

    assert captured["safety_state"] == "amber"
    assert captured["service_need"] == "crisis_support"


def test_explicit_service_need_override_reaches_ei_unchanged(monkeypatch):
    captured = {}

    monkeypatch.setattr(
        safety_intelligence,
        "_safety_stage_from_history",
        lambda history, question, fallback_state: "acute",
    )

    def fake_request(**kwargs):
        captured.update(kwargs)
        return {}

    monkeypatch.setattr(safety_intelligence, "_request_emergency_intelligence", fake_request)
    monkeypatch.setattr(
        safety_intelligence,
        "_initial_deterministic_safety_response",
        lambda **kwargs: {"resolver_status": "test"},
    )

    safety_intelligence.resolve_safety(
        query="I am about to hurt myself.",
        safety_state="acute",
        country="PH",
        service_need="crisis_support",
    )

    assert captured["safety_state"] == "acute"
    assert captured["service_need"] == "crisis_support"
