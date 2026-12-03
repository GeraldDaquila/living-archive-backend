"""Synthetic regression tests for opt-in bounded Provider Bank HTTP receipts."""
import hashlib
import json
import urllib.error

import provider_bank


class FakeResponse:
    status = 200
    headers = {"x-request-id": "req-qa-123", "authorization": "must-not-leak"}
    def __init__(self, body):
        self.body = body
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def read1(self, n): 
        body, self.body = self.body[:n], self.body[n:]
        return body


def test_http_success_receipt_is_bounded_and_digest_only(monkeypatch):
    body = json.dumps({"choices": [{"message": {"content": "synthetic"}}]}).encode()
    events = []
    previous = provider_bank.set_http_transport_receipt_sink(events.append)
    monkeypatch.setattr(provider_bank.urllib.request, "urlopen", lambda *a, **k: FakeResponse(body))
    try:
        result = provider_bank._http_json("https://mock.invalid", {}, {"qa": True}, "qa-lane", "qa-model")
    finally:
        provider_bank.set_http_transport_receipt_sink(previous)
    assert result["choices"][0]["message"]["content"] == "synthetic"
    assert events[0]["outcome"] == "request_prepared"
    terminal = events[-1]
    assert terminal["outcome"] == "http_response_received"
    assert terminal["http_status"] == 200
    assert terminal["request_id"] == "req-qa-123"
    assert terminal["response_sha256"] == hashlib.sha256(body).hexdigest()
    assert "authorization" not in str(events)
    assert "synthetic" not in str(events)


def test_http_error_receipt_has_status_not_body(monkeypatch):
    exc = urllib.error.HTTPError("https://mock.invalid", 429, "rate", {"x-request-id": "err-1"}, None)
    events = []
    previous = provider_bank.set_http_transport_receipt_sink(events.append)
    monkeypatch.setattr(provider_bank.urllib.request, "urlopen", lambda *a, **k: (_ for _ in ()).throw(exc))
    try:
        try: provider_bank._http_json("https://mock.invalid", {}, {}, "qa-lane", "qa-model")
        except provider_bank.ProviderCallError: pass
        else: raise AssertionError("HTTPError must be converted")
    finally:
        provider_bank.set_http_transport_receipt_sink(previous)
    terminal = events[-1]
    assert terminal["outcome"] == "http_error"
    assert terminal["http_status"] == 429
    assert terminal["error_category"] == "http_error"
    assert "rate" not in str(events)


def test_transport_receipt_sink_failure_does_not_change_result(monkeypatch):
    body = b'{"ok":true}'
    previous = provider_bank.set_http_transport_receipt_sink(
        lambda record: (_ for _ in ()).throw(RuntimeError("private observer error"))
    )
    monkeypatch.setattr(provider_bank.urllib.request, "urlopen", lambda *a, **k: FakeResponse(body))
    try:
        assert provider_bank._http_json("https://mock.invalid", {}, {}, "qa-lane", "qa-model") == {"ok": True}
    finally:
        provider_bank.set_http_transport_receipt_sink(previous)


def test_request_id_extractor_rejects_unbounded_or_unsafe_values():
    assert provider_bank._bounded_transport_request_id({"x-request-id": "abc-123"}) == "abc-123"
    assert provider_bank._bounded_transport_request_id({"x-request-id": "x" * 129}) is None
    assert provider_bank._bounded_transport_request_id({"x-request-id": "bad value"}) is None
    assert provider_bank._bounded_transport_request_id({"authorization": "secret"}) is None


def test_receipt_sinks_are_isolated_between_threads(monkeypatch):
    from concurrent.futures import ThreadPoolExecutor

    body = b'{"ok":true}'
    monkeypatch.setattr(provider_bank.urllib.request, "urlopen", lambda *a, **k: FakeResponse(body))
    left, right = [], []

    def run_with_sink(sink):
        with provider_bank.http_transport_receipt_scope(sink.append):
            provider_bank._http_json("https://mock.invalid", {}, {}, "qa-lane", "qa-model")

    with ThreadPoolExecutor(max_workers=2) as pool:
        a = pool.submit(run_with_sink, left)
        b = pool.submit(run_with_sink, right)
        a.result()
        b.result()

    assert left and right
    assert all(record["provider"] == "qa-lane" for record in left + right)
    assert left is not right
    assert left[0]["outcome"] == right[0]["outcome"] == "request_prepared"


def test_receipt_scope_propagates_through_asyncio_to_thread(monkeypatch):
    """The app's async request path uses asyncio.to_thread for sync provider work."""
    import asyncio

    body = b'{"ok":true}'
    events = []
    monkeypatch.setattr(
        provider_bank.urllib.request,
        "urlopen",
        lambda *a, **k: FakeResponse(body),
    )

    async def run_in_request_context():
        with provider_bank.http_transport_receipt_scope(events.append):
            return await asyncio.to_thread(
                provider_bank._http_json,
                "https://mock.invalid", {}, {}, "qa-lane", "qa-model",
            )

    assert asyncio.run(run_in_request_context()) == {"ok": True}
    assert [event["outcome"] for event in events] == [
        "request_prepared", "http_response_received",
    ]
    assert all(event["provider"] == "qa-lane" for event in events)



def test_request_prepared_receipt_follows_request_construction_and_precedes_urlopen(monkeypatch):
    """The marker must describe a constructed Request, never merely intent to build one."""
    events = []
    order = []
    original_request = provider_bank.urllib.request.Request

    def tracked_request(*args, **kwargs):
        request = original_request(*args, **kwargs)
        order.append("request_constructed")
        return request

    def tracked_urlopen(request, *args, **kwargs):
        assert isinstance(request, original_request)
        assert order == ["request_constructed", "request_prepared"]
        order.append("urlopen_entered")
        return FakeResponse(b'{"ok":true}')

    def receipt_sink(record):
        events.append(record)
        if record.get("outcome") == "request_prepared":
            order.append("request_prepared")

    monkeypatch.setattr(provider_bank.urllib.request, "Request", tracked_request)
    monkeypatch.setattr(provider_bank.urllib.request, "urlopen", tracked_urlopen)
    with provider_bank.http_transport_receipt_scope(receipt_sink):
        assert provider_bank._http_json("https://mock.invalid", {}, {}, "qa-lane", "qa-model") == {"ok": True}

    assert order == ["request_constructed", "request_prepared", "urlopen_entered"]
    assert [record["outcome"] for record in events] == [
        "request_prepared", "http_response_received",
    ]
