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


def test_receipt_selection_requires_same_operation_and_success():
    from scripts.capture_gold_star_matched_pairs import _matching_provider_receipt
    good = _receipt(operation="guide_composition", outcome="provider_response")
    unrelated = _receipt(operation="claim_adjudication", outcome="provider_response")
    failed = _receipt(operation="guide_composition", outcome="provider_error")
    assert _matching_provider_receipt([unrelated, failed, good], "guide_composition") == good
    assert _matching_provider_receipt([unrelated], "guide_composition") is None
    assert _matching_provider_receipt([good], "") is None
