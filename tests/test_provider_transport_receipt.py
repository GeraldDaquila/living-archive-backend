"""Contract tests for concrete-provider HTTP transport receipts."""
from dataclasses import replace

import pytest

from provider_transport_receipt import ProviderTransportReceipt


def make_receipt(body=b'{"choices":[]}'):
    return ProviderTransportReceipt.capture(
        invocation_id="invocation-123",
        provider="openai-compatible",
        model="model-a",
        endpoint="https://api.example.test/v1/chat/completions",
        http_status=200,
        response_bytes=body,
    )


def test_receipt_binds_invocation_endpoint_status_and_exact_body():
    body = b'{"choices":[{"message":{"content":"answer"}}]}'
    receipt = make_receipt(body)
    assert receipt.validate(
        invocation_id="invocation-123",
        provider="openai-compatible",
        model="model-a",
        endpoint="https://API.EXAMPLE.TEST:443/v1/chat/completions",
        http_status=200,
        response_bytes=body,
    )


@pytest.mark.parametrize(
    "changes",
    [
        {"invocation_id": "other-invocation"},
        {"provider": "other-provider"},
        {"model": "other-model"},
        {"endpoint": "https://other.example.test/v1/chat/completions"},
        {"endpoint": "https://api.example.test/v1/other"},
        {"http_status": 201},
        {"response_bytes": b'{"choices":[],"changed":true}'},
    ],
)
def test_receipt_rejects_mismatched_transport_observation(changes):
    body = b'{"choices":[]}'
    receipt = make_receipt(body)
    observed = {
        "invocation_id": "invocation-123",
        "provider": "openai-compatible",
        "model": "model-a",
        "endpoint": "https://api.example.test/v1/chat/completions",
        "http_status": 200,
        "response_bytes": body,
    }
    observed.update(changes)
    with pytest.raises(ValueError):
        receipt.validate(**observed)


@pytest.mark.parametrize("body", [None, b"", "not-bytes"])
def test_receipt_rejects_missing_or_untyped_raw_body(body):
    with pytest.raises(ValueError):
        ProviderTransportReceipt.capture(
            invocation_id="invocation-123",
            provider="provider",
            model="model",
            endpoint="https://api.example.test/v1",
            http_status=200,
            response_bytes=body,
        )


@pytest.mark.parametrize(
    "endpoint",
    [
        "http://api.example.test/v1",
        "https://user:secret@api.example.test/v1",
        "https://api.example.test/v1?key=secret",
        "https://api.example.test/v1#fragment",
        "https://api.example.test:invalid/v1",
        "",
    ],
)
def test_receipt_rejects_noncanonical_or_secret_bearing_endpoint(endpoint):
    with pytest.raises(ValueError):
        ProviderTransportReceipt.capture(
            invocation_id="invocation-123",
            provider="provider",
            model="model",
            endpoint=endpoint,
            http_status=200,
            response_bytes=b"body",
        )


def test_safe_metadata_redacts_path_query_and_response_body():
    body = b"private provider response"
    receipt = ProviderTransportReceipt.capture(
        invocation_id="invocation-123",
        provider="provider",
        model="model",
        endpoint="https://api.example.test/accounts/private-token/response",
        http_status=200,
        response_bytes=body,
    )
    metadata = receipt.safe_metadata()
    assert metadata["endpoint_origin"] == "https://api.example.test"
    assert "endpoint" not in metadata
    assert "private-token" not in repr(metadata)
    assert body.decode() not in repr(metadata)
    assert len(metadata["endpoint_path_sha256"]) == 64


def test_dataclass_tampering_is_detected():
    body = b'{"choices":[]}'
    receipt = make_receipt(body)
    tampered = replace(receipt, response_sha256="0" * 64)
    with pytest.raises(ValueError, match="does not match"):
        tampered.validate(
            invocation_id="invocation-123",
            provider="openai-compatible",
            model="model-a",
            endpoint="https://api.example.test/v1/chat/completions",
            http_status=200,
            response_bytes=body,
        )
