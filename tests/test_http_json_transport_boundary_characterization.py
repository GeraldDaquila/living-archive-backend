"""Characterize the production _http_json boundary with synthetic urllib responses.

No live provider or network calls are made. These tests document current behavior,
including where parsed output discards transport-level evidence.
"""
import io
import json
import urllib.error

import pytest

import provider_bank


class _Response:
    def __init__(self, body):
        self.body = body
        self.offset = 0
        self.read_sizes = []

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read1(self, size=-1):
        self.read_sizes.append(size)
        if self.offset >= len(self.body):
            return b""
        chunk = self.body[self.offset:self.offset + size]
        self.offset += len(chunk)
        return chunk


def _call_http_json(monkeypatch, response):
    calls = []

    def fake_urlopen(request, timeout=None):
        calls.append({"request": request, "timeout": timeout})
        if isinstance(response, BaseException):
            raise response
        return response

    monkeypatch.setattr(provider_bank.urllib.request, "urlopen", fake_urlopen)
    result = provider_bank._http_json(
        "https://synthetic.invalid/inference",
        {"Authorization": "Bearer synthetic"},
        {"prompt": "synthetic"},
        "synthetic-provider",
        "synthetic-model",
        timeout=3,
    )
    return result, calls


def test_http_json_success_returns_parsed_object_not_transport_receipt(monkeypatch):
    raw = b'{"choices":[{"message":{"content":"synthetic"}}]}'
    response = _Response(raw)

    result, calls = _call_http_json(monkeypatch, response)

    assert result == {"choices": [{"message": {"content": "synthetic"}}]}
    assert len(calls) == 1
    assert calls[0]["request"].method == "POST"
    assert calls[0]["timeout"] == 3
    assert response.offset == len(raw)
    # The adapter returns only parsed JSON; no raw bytes, digest, byte count,
    # response status, or transport identifier is exposed to its caller.
    assert not hasattr(result, "raw_body")
    assert not hasattr(result, "transport_id")


def test_http_json_http_error_keeps_only_bounded_excerpt(monkeypatch):
    body = b"x" * 700
    error = urllib.error.HTTPError(
        "https://synthetic.invalid/inference",
        503,
        "synthetic unavailable",
        {"Retry-After": "2"},
        io.BytesIO(body),
    )

    with pytest.raises(provider_bank.ProviderCallError) as caught:
        _call_http_json(monkeypatch, error)

    exc = caught.value
    assert exc.category == "http_error"
    assert exc.status_code == 503
    assert exc.retry_after == 2.0
    assert len(str(exc).split(": ", 1)[-1]) <= 400


def test_http_json_truncated_json_body_raises_decode_error(monkeypatch):
    response = _Response(b'{"choices":[')

    with pytest.raises(json.JSONDecodeError):
        _call_http_json(monkeypatch, response)


def test_http_json_body_timeout_is_classified(monkeypatch):
    class _TimeoutResponse(_Response):
        def read1(self, size=-1):
            raise TimeoutError("synthetic body read timeout")

    with pytest.raises(provider_bank.ProviderCallError) as caught:
        _call_http_json(monkeypatch, _TimeoutResponse(b""))

    assert caught.value.category == "timeout"
