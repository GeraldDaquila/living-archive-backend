"""Tests for raw HTTP receipt capture at the shared Provider Bank boundary."""
import json

import provider_bank


class _FakeHTTPResponse:
    def __init__(self, body, url, status=200):
        self._body = body
        self._read = False
        self._url = url
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read1(self, size):
        if self._read:
            return b""
        self._read = True
        return self._body

    def geturl(self):
        return self._url

    def getcode(self):
        return self.status


def test_http_json_captures_receipt_before_json_decode_and_keeps_dict_contract(monkeypatch):
    raw = b'{"choices":[{"message":{"content":"verified"}}]}'
    endpoint = "https://api.example.test/v1/chat/completions?key=do-not-retain"
    response = _FakeHTTPResponse(raw, endpoint)
    monkeypatch.setattr(provider_bank.urllib.request, "urlopen",
                        lambda request, timeout: response)

    result = provider_bank._http_json(
        endpoint, {"Authorization": "Bearer secret"},
        {"messages": []}, "test-provider", "test-model", timeout=2,
    )

    assert isinstance(result, dict)
    assert result["choices"][0]["message"]["content"] == "verified"
    receipt = result.transport_receipt
    assert receipt.provider == "test-provider"
    assert receipt.model == "test-model"
    assert receipt.http_status == 200
    assert receipt.response_length == len(raw)
    assert receipt.validate(
        invocation_id=receipt.invocation_id,
        provider="test-provider",
        model="test-model",
        endpoint="https://api.example.test/v1/chat/completions",
        http_status=200,
        response_bytes=raw,
    )
    metadata = receipt.safe_metadata()
    assert "do-not-retain" not in repr(metadata)
    assert "key=" not in repr(metadata)
    assert "secret" not in repr(metadata)


def test_http_json_receipt_binds_actual_redirected_response_url(monkeypatch):
    raw = b'{"result":{"response":"ok"}}'
    response = _FakeHTTPResponse(
        raw, "https://edge.example.test/v1/inference?token=private"
    )
    monkeypatch.setattr(provider_bank.urllib.request, "urlopen",
                        lambda request, timeout: response)

    result = provider_bank._http_json(
        "https://origin.example.test/v1/inference", {},
        {"input": "test"}, "workers_ai", "model-x", timeout=2,
    )

    assert result.transport_receipt.endpoint_origin == "https://edge.example.test"
    assert result.transport_receipt.validate(
        invocation_id=result.transport_receipt.invocation_id,
        provider="workers_ai",
        model="model-x",
        endpoint="https://edge.example.test/v1/inference",
        http_status=200,
        response_bytes=raw,
    )
