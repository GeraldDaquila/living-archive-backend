"""Fail-closed provider attribution receipt checks for isolated matched-pair capture."""
from scripts.capture_gold_star_matched_pairs import _receipt_confirms_provider_response


def _receipt(**overrides):
    base = {
        "provider_invoked": True,
        "provider": "groq",
        "model": "qwen/qwen3.8-27b",
        "outcome": "provider_response",
    }
    base.update(overrides)
    return base


def test_matching_successful_adapter_receipt_confirms_provider_generation():
    assert _receipt_confirms_provider_response(
        True, "groq", "qwen/qwen3.8-27b", _receipt()
    ) is True


def test_missing_receipt_fails_closed_even_if_response_claims_llm():
    assert _receipt_confirms_provider_response(
        True, "groq", "qwen/qwen3.8-27b", None
    ) is False


def test_provider_error_receipt_does_not_count_as_generation():
    assert _receipt_confirms_provider_response(
        True, "groq", "qwen/qwen3.8-27b", _receipt(outcome="provider_error")
    ) is False


def test_mismatched_provider_or_model_receipt_fails_closed():
    assert _receipt_confirms_provider_response(
        True, "openrouter", "qwen/qwen3.8-27b", _receipt()
    ) is False
    assert _receipt_confirms_provider_response(
        True, "groq", "different-model", _receipt()
    ) is False


def test_receipt_cannot_override_non_llm_response_provenance():
    assert _receipt_confirms_provider_response(
        False, "groq", "qwen/qwen3.8-27b", _receipt()
    ) is False
