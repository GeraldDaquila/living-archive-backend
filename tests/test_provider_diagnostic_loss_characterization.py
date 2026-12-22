"""Characterize best-effort provider diagnostic observer failure semantics.

No provider transport is invoked by these tests.
"""
from types import SimpleNamespace

import provider_bank


def test_provider_diagnostic_observer_exception_is_swallowed(monkeypatch):
    calls = []

    def broken_observer(record):
        calls.append(dict(record))
        raise RuntimeError("synthetic observer failure")

    previous = provider_bank.get_provider_boundary_diagnostic_sink()
    try:
        provider_bank.set_provider_boundary_diagnostic_sink(broken_observer)
        # Both boundary events are attempted; observer failures do not escape.
        provider_bank._emit_provider_boundary_diagnostic({
            "provider": "synthetic",
            "model": "synthetic-model",
            "outcome": "attempt_started",
        })
        provider_bank._emit_provider_boundary_diagnostic({
            "provider": "synthetic",
            "model": "synthetic-model",
            "outcome": "provider_error",
        })
    finally:
        provider_bank.set_provider_boundary_diagnostic_sink(previous)

    assert [item["outcome"] for item in calls] == [
        "attempt_started", "provider_error"
    ]


def test_provider_diagnostic_observer_failure_has_no_drop_counter_or_health_snapshot():
    # Current source swallows observer exceptions but exposes no accounting
    # counter or health snapshot for those lost events.
    assert not hasattr(
        provider_bank, "_PROVIDER_BOUNDARY_DIAGNOSTIC_DROPPED_EVENTS"
    )
    assert not hasattr(
        provider_bank, "get_provider_boundary_diagnostic_health"
    )


def test_provider_result_is_unchanged_when_diagnostic_observer_raises(monkeypatch):
    class _Reservation:
        def settle_output(self, result):
            self.result = result

        def release(self):
            pass

    result = SimpleNamespace(text="synthetic provider output")
    monkeypatch.setattr(
        provider_bank, "reserve_provider_call",
        lambda *args, **kwargs: _Reservation(),
    )
    monkeypatch.setattr(
        provider_bank, "_call",
        lambda *args, **kwargs: result,
    )

    def broken_observer(record):
        raise RuntimeError("synthetic observer failure")

    previous = provider_bank.get_provider_boundary_diagnostic_sink()
    try:
        provider_bank.set_provider_boundary_diagnostic_sink(broken_observer)
        actual = provider_bank._quota_guarded_call(
            SimpleNamespace(),
            {"provider": "synthetic", "model": "synthetic-model"},
            [{"role": "user", "content": "synthetic"}],
            32,
            schema={"mode": "text"},
            operation="synthetic_test",
        )
    finally:
        provider_bank.set_provider_boundary_diagnostic_sink(previous)

    assert actual is result
    assert actual.text == "synthetic provider output"
