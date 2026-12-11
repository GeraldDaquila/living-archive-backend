import json
import provider_bank


class _Response:
    status = 200
    def __init__(self, body):
        self.body = body
        self.read = False
    def __enter__(self):
        return self
    def __exit__(self, *args):
        return False
    def read1(self, size):
        if self.read:
            return b""
        self.read = True
        return self.body


def test_http_json_keeps_exact_response_receipt_private(monkeypatch):
    raw = b'{"choices":[{"message":{"content":"hello"}}]}'
    response = _Response(raw)
    monkeypatch.setattr(provider_bank.urllib.request, "urlopen", lambda *args, **kwargs: response)
    parsed = provider_bank._http_json("https://provider.invalid", {}, {}, "test-provider", "test-model", timeout=2)
    assert parsed["choices"][0]["message"]["content"] == "hello"
    receipt = parsed.transport_receipt
    receipt.validate(receipt.attempt)
    assert receipt.evidence_kind == "http_response_bytes"
    assert receipt.raw_body == raw
    assert receipt.body_length == len(raw)
    assert "transport_receipt" not in parsed
    assert receipt.attempt.provider == "test-provider"
    assert receipt.attempt.model == "test-model"
