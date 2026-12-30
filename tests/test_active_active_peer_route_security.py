"""Direct handler security tests for the active-active peer capability route.

The route handler is invoked with a synthetic Request-shaped object so auth
ordering and provider non-invocation are tested without network/provider calls.
"""
import asyncio

import pytest
from fastapi import HTTPException

import main
import provider_peer_auth as peer


class FakeRequest:
    def __init__(self, headers=None, body=None, chunks=None):
        self.headers = headers or {}
        if body is None:
            self.body = b"{}"
        elif isinstance(body, (bytes, bytearray)):
            self.body = bytes(body)
        else:
            import json
            self.body = json.dumps(body).encode("utf-8")
        self.chunks = chunks
        self.stream_called = False

    async def stream(self):
        self.stream_called = True
        for chunk in (self.chunks if self.chunks is not None else [self.body]):
            yield chunk


def _invoke(request):
    return asyncio.run(main._active_active_guide_capability_route(request))


@pytest.mark.parametrize("headers", [
    {},
    {"X-Living-Archive-Peer-Key": "wrong-peer-token"},
    {"X-Living-Archive-Peer-Key": "gateway-token-only"},
])
def test_peer_route_rejects_missing_or_wrong_credentials_before_body_or_provider(
    monkeypatch, headers
):
    monkeypatch.setenv(peer.PEER_SECRET_ENV, "peer-route-token")
    monkeypatch.setenv("USE_PROVIDER_BANK_SHARED_SECRET", "gateway-token-only")
    provider_calls = []
    monkeypatch.setattr(
        main,
        "execute_provider_gateway",
        lambda **kwargs: provider_calls.append(kwargs),
    )
    request = FakeRequest(headers=headers)

    with pytest.raises(HTTPException) as error:
        _invoke(request)

    assert error.value.status_code == 401
    assert request.stream_called is False
    assert provider_calls == []


def test_peer_route_fails_closed_when_peer_secret_is_unconfigured(monkeypatch):
    monkeypatch.delenv(peer.PEER_SECRET_ENV, raising=False)
    monkeypatch.delenv(peer.PEER_SECRET_PREVIOUS_ENV, raising=False)
    provider_calls = []
    monkeypatch.setattr(
        main,
        "execute_provider_gateway",
        lambda **kwargs: provider_calls.append(kwargs),
    )
    request = FakeRequest(headers={"X-Living-Archive-Peer-Key": "stale-token"})

    with pytest.raises(HTTPException) as error:
        _invoke(request)

    assert error.value.status_code == 503
    assert request.stream_called is False
    assert provider_calls == []


def test_peer_route_valid_auth_reaches_payload_validation_without_provider_call(
    monkeypatch,
):
    monkeypatch.setenv(peer.PEER_SECRET_ENV, "peer-route-token")
    monkeypatch.delenv(peer.PEER_SECRET_PREVIOUS_ENV, raising=False)
    provider_calls = []
    monkeypatch.setattr(
        main,
        "execute_provider_gateway",
        lambda **kwargs: provider_calls.append(kwargs),
    )
    request = FakeRequest(
        headers={"X-Living-Archive-Peer-Key": "peer-route-token"},
        body={"contract_version": "v1", "operation": "not-allowed"},
    )

    response = _invoke(request)

    assert response.status_code == 400
    assert response.body == b'{"ok":false,"error":"unsupported_active_active_operation"}'
    assert request.stream_called is True
    assert provider_calls == []


def test_peer_route_rejects_declared_oversized_body_before_stream_read(monkeypatch):
    monkeypatch.setenv(peer.PEER_SECRET_ENV, "peer-route-token")
    provider_calls = []
    monkeypatch.setattr(
        main,
        "execute_provider_gateway",
        lambda **kwargs: provider_calls.append(kwargs),
    )
    request = FakeRequest(
        headers={
            "X-Living-Archive-Peer-Key": "peer-route-token",
            "content-length": str(main.ACTIVE_ACTIVE_PEER_MAX_BODY_BYTES + 1),
        },
        body=b"{}",
    )

    with pytest.raises(HTTPException) as error:
        _invoke(request)

    assert error.value.status_code == 413
    assert request.stream_called is False
    assert provider_calls == []


def test_peer_route_rejects_streamed_oversized_body_before_json_or_provider(monkeypatch):
    monkeypatch.setenv(peer.PEER_SECRET_ENV, "peer-route-token")
    provider_calls = []
    monkeypatch.setattr(
        main,
        "execute_provider_gateway",
        lambda **kwargs: provider_calls.append(kwargs),
    )
    request = FakeRequest(
        headers={"X-Living-Archive-Peer-Key": "peer-route-token"},
        chunks=[b"x" * main.ACTIVE_ACTIVE_PEER_MAX_BODY_BYTES, b"x"],
    )

    with pytest.raises(HTTPException) as error:
        _invoke(request)

    assert error.value.status_code == 413
    assert request.stream_called is True
    assert provider_calls == []


def test_peer_route_rejects_oversized_message_and_schema(monkeypatch):
    monkeypatch.setenv(peer.PEER_SECRET_ENV, "peer-route-token")
    provider_calls = []
    monkeypatch.setattr(
        main,
        "execute_provider_gateway",
        lambda **kwargs: provider_calls.append(kwargs),
    )
    oversized_message = FakeRequest(
        headers={"X-Living-Archive-Peer-Key": "peer-route-token"},
        body={
            "contract_version": "v1",
            "operation": "general_guide_composition",
            "messages": [{"role": "user", "content": "x" * (main.ACTIVE_ACTIVE_PEER_MAX_MESSAGE_CHARS + 1)}],
        },
    )
    response = _invoke(oversized_message)
    assert response.status_code == 413

    oversized_schema = FakeRequest(
        headers={"X-Living-Archive-Peer-Key": "peer-route-token"},
        body={
            "contract_version": "v1",
            "operation": "general_guide_composition",
            "messages": [{"role": "user", "content": "hello"}],
            "schema": {"large": "x" * main.ACTIVE_ACTIVE_PEER_MAX_SCHEMA_BYTES},
        },
    )
    response = _invoke(oversized_schema)
    assert response.status_code == 413
    assert provider_calls == []
