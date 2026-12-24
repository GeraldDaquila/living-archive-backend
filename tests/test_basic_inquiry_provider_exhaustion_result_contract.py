"""Regression tests for the provider-exhaustion deterministic recovery contract."""

import main


def test_missing_deterministic_recovery_is_normalized_without_attribute_error():
    result = main._normalize_basic_inquiry_recovery_result(None)

    assert isinstance(result, dict)
    assert result["response"] == ""
    assert result["provider"] == "rejected_non_substantive_recovery"
    assert result["model"] == "recovery-contract-empty"


def test_string_deterministic_recovery_is_wrapped_as_visitor_response():
    result = main._normalize_basic_inquiry_recovery_result("  A bounded answer.  ")

    assert result["response"] == "A bounded answer."
    assert result["provider"] == "bounded_string_recovery_normalized"
    assert result["recommendation"] is None


def test_dictionary_deterministic_recovery_is_preserved():
    original = {
        "response": "A complete answer.",
        "provider": "registered_recovery",
        "recommendation": None,
    }

    result = main._normalize_basic_inquiry_recovery_result(original)

    assert result is original
    assert result["response"] == "A complete answer."
    assert result["provider"] == "registered_recovery"

def test_provider_exhaustion_continues_when_deterministic_recovery_is_missing(monkeypatch):
    monkeypatch.setattr(
        main,
        "_basic_inquiry_round1_deterministic_response",
        lambda *args, **kwargs: None,
    )

    result = main._basic_inquiry_provider_exhaustion_response(
        "What is a practical starting point for a difficult decision?",
        {},
        {"context_blocks": ""},
    )

    assert isinstance(result, dict)
    assert isinstance(result.get("response"), str)
    assert isinstance(result.get("provider"), str) and result["provider"]

def test_deterministic_recovery_handles_available_recommendation_without_doorway():
    result = main._basic_inquiry_round1_deterministic_response(
        "What practical mechanisms can a small nonprofit use to implement accountability?",
        {},
        {"authoritative_doorway": None},
        recommendation_available=True,
    )

    assert isinstance(result, dict)
    assert isinstance(result.get("response"), str) and result["response"]
    assert result["recommendation"] is None
    assert result["doorway_url"] == ""



def test_rejected_provider_exhaustion_returns_explicit_nonempty_visitor_notice():
    result = main._provider_exhaustion_unavailable_result()

    assert result["response"]
    assert "could not produce a sufficiently reliable answer" in result["response"]
    assert result["provider"] == "rejected_non_substantive_recovery"
    assert result["model"] == "quality-gate-rejection"
    assert result["recommendation"] is None
