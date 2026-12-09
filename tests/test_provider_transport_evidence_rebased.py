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
