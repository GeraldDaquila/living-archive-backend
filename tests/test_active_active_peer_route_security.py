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


async def _asgi_post_peer_route(headers, chunks):
    """Exercise the registered FastAPI route through its real ASGI interface."""
    messages = []
    pending = list(chunks)
    async def receive():
        if pending:
            body = pending.pop(0)
            return {
                "type": "http.request",
                "body": body,
                "more_body": bool(pending),
            }
        return {"type": "http.disconnect"}

    async def send(message):
        messages.append(message)

    scope = {
        "type": "http",
        "asgi": {"version": "3.0", "spec_version": "2.3"},
        "http_version": "1.1",
        "method": "POST",
        "scheme": "https",
        "path": "/api/active-active-guide-capability",
        "raw_path": b"/api/active-active-guide-capability",
        "query_string": b"",
        "root_path": "",
        "headers": headers,
        "client": ("127.0.0.1", 12345),
        "server": ("testserver", 443),
    }
    await main._FASTAPI_APP(scope, receive, send)
    start = next(item for item in messages if item["type"] == "http.response.start")
    body = b"".join(
        item.get("body", b"")
        for item in messages
        if item["type"] == "http.response.body"
    )
    return start["status"], body


def test_asgi_route_rejects_oversized_declared_body(monkeypatch):
    monkeypatch.setenv(peer.PEER_SECRET_ENV, "peer-route-token")
    provider_calls = []
    monkeypatch.setattr(
        main,
        "execute_provider_gateway",
        lambda **kwargs: provider_calls.append(kwargs),
    )
    status, body = asyncio.run(_asgi_post_peer_route(
        [
            (b"x-living-archive-peer-key", b"peer-route-token"),
            (b"content-length", str(main.ACTIVE_ACTIVE_PEER_MAX_BODY_BYTES + 1).encode()),
            (b"content-type", b"application/json"),
        ],
        [b"{}"],
    ))
    assert status == 413
    assert b"too large" in body.lower()
    assert provider_calls == []


def test_asgi_route_rejects_oversized_chunked_body(monkeypatch):
    monkeypatch.setenv(peer.PEER_SECRET_ENV, "peer-route-token")
    provider_calls = []
    monkeypatch.setattr(
        main,
        "execute_provider_gateway",
        lambda **kwargs: provider_calls.append(kwargs),
    )
    status, body = asyncio.run(_asgi_post_peer_route(
        [
            (b"x-living-archive-peer-key", b"peer-route-token"),
            (b"content-type", b"application/json"),
        ],
        [b"x" * main.ACTIVE_ACTIVE_PEER_MAX_BODY_BYTES, b"x"],
    ))
    assert status == 413
    assert b"too large" in body.lower()
    assert provider_calls == []


def test_asgi_route_rejects_missing_peer_auth_before_consuming_body(monkeypatch):
    monkeypatch.setenv(peer.PEER_SECRET_ENV, "peer-route-token")
    provider_calls = []
    monkeypatch.setattr(
        main,
        "execute_provider_gateway",
        lambda **kwargs: provider_calls.append(kwargs),
    )
    consumed = []
    async def receive():
        consumed.append(True)
        return {"type": "http.request", "body": b"{}", "more_body": False}

    messages = []
    async def send(message):
        messages.append(message)

    scope = {
        "type": "http",
        "asgi": {"version": "3.0", "spec_version": "2.3"},
        "http_version": "1.1",
        "method": "POST",
        "scheme": "https",
        "path": "/api/active-active-guide-capability",
        "raw_path": b"/api/active-active-guide-capability",
        "query_string": b"",
        "root_path": "",
        "headers": [(b"content-type", b"application/json")],
        "client": ("127.0.0.1", 12345),
        "server": ("testserver", 443),
    }
    asyncio.run(main._FASTAPI_APP(scope, receive, send))
    start = next(item for item in messages if item["type"] == "http.response.start")
    assert start["status"] == 401
    assert consumed == []
    assert provider_calls == []


@pytest.mark.parametrize("field,value,error", [
    ("max_tokens", "not-an-integer", "invalid_active_active_max_tokens"),
    ("max_tokens", True, "invalid_active_active_max_tokens"),
    ("schema", ["not", "an", "object"], "invalid_active_active_schema"),
    ("schema", "not-an-object", "invalid_active_active_schema"),
])
def test_peer_route_rejects_malformed_optional_field_types(
    monkeypatch, field, value, error
):
    monkeypatch.setenv(peer.PEER_SECRET_ENV, "peer-route-token")
    provider_calls = []
    monkeypatch.setattr(
        main,
        "execute_provider_gateway",
        lambda **kwargs: provider_calls.append(kwargs),
    )
    body = {
        "contract_version": "v1",
        "operation": "general_guide_composition",
        "messages": [{"role": "user", "content": "hello"}],
        field: value,
    }
    response = _invoke(FakeRequest(
        headers={"X-Living-Archive-Peer-Key": "peer-route-token"},
        body=body,
    ))
    assert response.status_code == 400
    assert error.encode() in response.body
    assert provider_calls == []
