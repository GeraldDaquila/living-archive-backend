"""Fail-closed request-operation receipt checks for isolated matched-pair capture."""
from scripts.capture_gold_star_matched_pairs import (
    _matching_provider_receipt,
    _receipt_confirms_provider_response,
)


def _receipt(**overrides):
    base = {
        "provider_invoked": True, "provider": "qa-provider", "model": "qa-model",
        "outcome": "provider_response", "operation": "general_guide_composition",
    }
    base.update(overrides)
    return base


def test_matching_successful_adapter_receipt_confirms_provider_generation():
    assert _receipt_confirms_provider_response(True, "qa-provider", "qa-model", _receipt())


def test_missing_receipt_fails_closed_even_if_payload_claims_llm():
    assert not _receipt_confirms_provider_response(True, "qa-provider", "qa-model", None)


def test_failed_adapter_receipt_does_not_count_as_generation():
    assert not _receipt_confirms_provider_response(
        True, "qa-provider", "qa-model", _receipt(outcome="provider_error")
    )


def test_mismatched_provider_or_model_fails_closed():
    assert not _receipt_confirms_provider_response(True, "other-provider", "qa-model", _receipt())
    assert not _receipt_confirms_provider_response(True, "qa-provider", "other-model", _receipt())


def test_receipt_cannot_override_non_llm_provenance():
    assert not _receipt_confirms_provider_response(False, "qa-provider", "qa-model", _receipt())


def test_receipt_must_match_request_operation_and_success():
    unrelated = _receipt(operation="claim_adjudication")
    failed = _receipt(outcome="provider_error")
    matching = _receipt()
    assert _matching_provider_receipt([unrelated, failed, matching], "general_guide_composition") == matching
    assert _matching_provider_receipt([unrelated, failed], "general_guide_composition") is None
    assert _matching_provider_receipt([matching], "") is None
