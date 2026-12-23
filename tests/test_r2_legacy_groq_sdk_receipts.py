"""R2 acceptance tests for the protected legacy Groq SDK path."""
from types import SimpleNamespace

import provider_evidence
import use_core


def test_legacy_groq_sdk_helper_records_success_metadata_only():
    records = []
    provider_evidence.set_observer(records.append)
    response = SimpleNamespace(status_code=200)
    try:
        returned = use_core._groq_sdk_call_with_receipt(lambda: response)
    finally:
        provider_evidence.set_observer(None)

    assert returned is response
    assert len(records) == 1
    receipt = records[0]
    assert receipt["transport_kind"] == "groq_sdk"
    assert receipt["retry_policy"] == "sdk_retries_disabled"
    assert receipt["outcome"] == "sdk_response_received"
    assert receipt["status_code"] == 200
    assert receipt["body_bytes_captured"] == 0
    assert receipt["body_sha256"] is None
    assert receipt["body_complete"] is False


def test_legacy_groq_sdk_helper_records_error_and_reraises():
    class SDKError(RuntimeError):
        status_code = 429

    records = []
    provider_evidence.set_observer(records.append)
    error = SDKError("rate limited")
    try:
        try:
            use_core._groq_sdk_call_with_receipt(lambda: (_ for _ in ()).throw(error))
        except SDKError as raised:
            assert raised is error
        else:
            raise AssertionError("SDK exception must propagate")
    finally:
        provider_evidence.set_observer(None)

    assert len(records) == 1
    receipt = records[0]
    assert receipt["transport_kind"] == "groq_sdk"
    assert receipt["retry_policy"] == "sdk_retries_disabled"
    assert receipt["outcome"] == "sdk_error"
    assert receipt["status_code"] == 429
    assert receipt["body_bytes_captured"] == 0
    assert receipt["body_sha256"] is None
    assert receipt["body_complete"] is False


def test_protected_core_constructs_groq_client_with_sdk_retries_disabled():
    import inspect

    source = inspect.getsource(use_core)
    assert "Groq(api_key=GROQ_API_KEY, max_retries=0)" in source
