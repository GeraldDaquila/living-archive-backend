import provider_bank
from provider_transport_evidence import AttemptIdentity, TransportReceipt, AcceptedOutputLineage

class _HTTPResponse:
    status = 200
    def __init__(self, body): self.body, self.done = body, False
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def read1(self, size):
        if self.done: return b""
        self.done = True
        return self.body

def test_http_boundary_preserves_exact_body_receipt(monkeypatch):
    raw = b'{"result":"ok"}'
    monkeypatch.setattr(provider_bank.urllib.request, "urlopen", lambda *a, **k: _HTTPResponse(raw))
    parsed = provider_bank._http_json("https://provider.invalid", {}, {}, "p", "m", timeout=2)
    receipt = parsed.transport_receipt
    assert parsed["result"] == "ok"
    assert receipt.evidence_kind == "http_response_bytes"
    assert receipt.raw_body == raw and receipt.body_length == len(raw)
    assert receipt.validate(receipt.attempt)
    assert "transport_receipt" not in parsed

def test_receipt_rejects_other_attempt_and_tampering():
    a = AttemptIdentity.create("p", "m", "op", 1)
    b = AttemptIdentity.create("p", "m", "op", 2)
    r = TransportReceipt.from_http(a, 200, b"body")
    try: r.validate(b)
    except ValueError: pass
    else: raise AssertionError("cross-attempt receipt accepted")
    object.__setattr__(r, "raw_body", b"evil")
    try: r.validate(a)
    except ValueError: pass
    else: raise AssertionError("tampered receipt accepted")

def test_sdk_extraction_is_not_mislabeled_as_wire():
    a = AttemptIdentity.create("groq", "model", "sdk", 1)
    r = TransportReceipt.from_sdk_extraction(a, "answer", "FakeSDKResponse", complete=True)
    assert r.evidence_kind == "sdk_extracted_response" and r.raw_body == b""
    assert r.validate(a)

def test_lineage_requires_named_transformations():
    a = AttemptIdentity.create("p", "m", "op", 1)
    r = TransportReceipt.from_http(a, 200, b"{}")
    lineage = AcceptedOutputLineage.bind(r, a, "{}", {}, {"ok": True}, ("decode", "validate"))
    assert lineage.validate(r, a)
    try: AcceptedOutputLineage.bind(r, a, "{}", {}, {}, ("decode", ""))
    except ValueError: pass
    else: raise AssertionError("empty transformation step accepted")


def test_openai_compatible_adapter_preserves_http_receipt(monkeypatch):
    receipt_attempt = AttemptIdentity.create("openrouter", "model", "provider_http", 1)
    receipt = TransportReceipt.from_http(receipt_attempt, 200, b'{"choices":[{"message":{"content":"hello"}}]}')
    response = provider_bank._ProviderJSONResponse(
        {"choices": [{"message": {"content": "hello"}, "finish_reason": "stop"}], "usage": {}},
        receipt,
    )
    monkeypatch.setattr(provider_bank, "_http_json", lambda *a, **k: response)
    output = provider_bank._openai_compatible(
        "https://provider.invalid/v1", "test-key", "openrouter", "model",
        [{"role": "user", "content": "test"}], 100, {"mode": "text"},
    )
    assert str(output) == "hello"
    assert output.transport_receipt is receipt
    assert output.transport_receipt.validate(receipt_attempt)


def test_gateway_propagates_selected_attempt_receipt_and_lineage(monkeypatch):
    import provider_gateway_service
    receipt = {"evidence_kind": "http_response_bytes", "status_code": 200, "body_sha256": "a" * 64, "body_length": 42, "complete": True}
    attempt = {"attempt_id": "attempt-abc", "provider": "p", "model": "m", "operation": "hrn_relational", "ordinal": 2}
    lineage = {"receipt_sha256": "a" * 64, "extracted_sha256": "b" * 64, "parsed_sha256": "c" * 64, "accepted_sha256": "d" * 64, "transformations": ["extract", "parse", "validate"]}
    monkeypatch.setattr(provider_gateway_service, "provider_bank_route", lambda **kwargs: {
        "parsed": {"response": "answer"}, "provider": "p", "model": "m", "preference_order": ["p"],
        "_provider_attempt_identity": attempt, "_provider_receipt": receipt, "_provider_output_lineage": lineage,
    })
    result = provider_gateway_service.execute(
        operation="hrn_relational", messages=[{"role": "user", "content": "hello"}],
        max_tokens=200, use_core=object(),
    )
    assert result["ok"] is True
    assert result["provider_attempt"] == attempt
    assert result["provider_receipt"] == receipt
    assert result["provider_output_lineage"] == lineage
    assert "raw_body" not in str(result)


def test_physical_attempt_ordinals_advance_for_retries_and_corrections():
    import provider_bank
    operation_token = provider_bank._PROVIDER_OPERATION_CONTEXT.set("hrn_relational")
    state = {"provider": "p", "model": "m", "operation": "hrn_relational", "ordinal": 0}
    evidence_token = provider_bank._PROVIDER_EVIDENCE_CONTEXT.set(state)
    try:
        first = provider_bank._new_physical_attempt("p", "m")
        second = provider_bank._new_physical_attempt("p", "m")
    finally:
        provider_bank._PROVIDER_EVIDENCE_CONTEXT.reset(evidence_token)
        provider_bank._PROVIDER_OPERATION_CONTEXT.reset(operation_token)
    assert first.attempt_id != second.attempt_id
    assert first.ordinal == 1 and second.ordinal == 2
    assert first.operation == second.operation == "hrn_relational"


def test_http_receipt_rejects_non_success_status():
    a = AttemptIdentity.create("p", "m", "op", 1)
    receipt = TransportReceipt.from_http(a, 503, b'{"error":"unavailable"}')
    try:
        receipt.validate(a)
    except ValueError as exc:
        assert "status" in str(exc)
    else:
        raise AssertionError("unsuccessful HTTP receipt was accepted")
