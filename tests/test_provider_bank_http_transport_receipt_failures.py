"""Additional synthetic failure-path coverage for bounded transport receipts."""
import urllib.error

import provider_bank


def _with_receipt_sink(monkeypatch, sink):
    previous = provider_bank.set_http_transport_receipt_sink(sink)
    monkeypatch.addfinalizer(lambda: provider_bank.set_http_transport_receipt_sink(previous))


def test_url_error_emits_bounded_network_failure_receipt(monkeypatch):
    events = []
    previous = provider_bank.set_http_transport_receipt_sink(events.append)
    monkeypatch.setattr(
        provider_bank.urllib.request,
        "urlopen",
        lambda *a, **k: (_ for _ in ()).throw(urllib.error.URLError("private endpoint detail")),
    )
    try:
        try:
            provider_bank._http_json("https://mock.invalid", {}, {}, "qa-lane", "qa-model")
        except provider_bank.ProviderCallError as exc:
            assert exc.category == "network_failure"
        else:
            raise AssertionError("URLError must be converted to ProviderCallError")
    finally:
        provider_bank.set_http_transport_receipt_sink(previous)

    assert events[-1]["outcome"] == "network_error"
    assert events[-1]["error_category"] == "network_failure"
    assert "private endpoint detail" not in str(events)


def test_timeout_emits_timeout_receipt_without_exception_text(monkeypatch):
    events = []
    previous = provider_bank.set_http_transport_receipt_sink(events.append)
    monkeypatch.setattr(
        provider_bank.urllib.request,
        "urlopen",
        lambda *a, **k: (_ for _ in ()).throw(TimeoutError("private timeout detail")),
    )
    try:
        try:
            provider_bank._http_json("https://mock.invalid", {}, {}, "qa-lane", "qa-model")
        except provider_bank.ProviderCallError as exc:
            assert exc.category == "timeout"
        else:
            raise AssertionError("TimeoutError must be converted to ProviderCallError")
    finally:
        provider_bank.set_http_transport_receipt_sink(previous)

    assert events[-1]["outcome"] == "timeout"
    assert events[-1]["error_category"] == "timeout"
    assert "private timeout detail" not in str(events)
