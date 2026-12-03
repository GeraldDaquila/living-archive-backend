"""Regression tests for optional bounded Provider Bank adapter diagnostics."""
import provider_bank


class Reservation:
    def settle_output(self, result):
        pass

    def release(self):
        pass


def test_adapter_observer_reports_actual_success_and_operation(monkeypatch):
    events = []
    provider_bank.set_provider_boundary_diagnostic_sink(events.append)
    monkeypatch.setattr(provider_bank, "reserve_provider_call", lambda *args: Reservation())
    monkeypatch.setattr(provider_bank, "_call", lambda *args, **kwargs: "synthetic answer")
    try:
        result = provider_bank._quota_guarded_call(
            None, {"provider": "qa-provider", "model": "qa-model"},
            [{"role": "user", "content": "synthetic"}], 20,
            operation="qa_capture_operation",
        )
    finally:
        provider_bank.set_provider_boundary_diagnostic_sink(None)
    assert result == "synthetic answer"
    assert events[0]["outcome"] == "attempt_started"
    assert events[0]["provider_invoked"] is True
    assert events[-1]["outcome"] == "provider_response"
    assert events[-1]["operation"] == "qa_capture_operation"
    assert "content" not in events[0]


def test_observer_failure_does_not_change_provider_result(monkeypatch):
    provider_bank.set_provider_boundary_diagnostic_sink(
        lambda record: (_ for _ in ()).throw(RuntimeError("observer failure"))
    )
    monkeypatch.setattr(provider_bank, "reserve_provider_call", lambda *args: Reservation())
    monkeypatch.setattr(provider_bank, "_call", lambda *args, **kwargs: "answer unaffected")
    try:
        result = provider_bank._quota_guarded_call(
            None, {"provider": "qa-provider", "model": "qa-model"},
            [{"role": "user", "content": "synthetic"}], 20,
            operation="qa_capture_operation",
        )
    finally:
        provider_bank.set_provider_boundary_diagnostic_sink(None)
    assert result == "answer unaffected"


def test_quota_denial_receipt_is_pretransport_and_fail_closed(monkeypatch):
    events = []
    provider_bank.set_provider_boundary_diagnostic_sink(events.append)
    monkeypatch.setattr(
        provider_bank, "reserve_provider_call",
        lambda *args: (_ for _ in ()).throw(
            provider_bank.QuotaAdmissionDenied("qa-provider", "qa-model", "tpm_budget")
        ),
    )
    try:
        try:
            provider_bank._quota_guarded_call(
                None, {"provider": "qa-provider", "model": "qa-model"},
                [{"role": "user", "content": "synthetic"}], 20,
                operation="qa_capture_operation",
            )
        except provider_bank.QuotaAdmissionDenied:
            pass
        else:
            raise AssertionError("quota denial should propagate")
    finally:
        provider_bank.set_provider_boundary_diagnostic_sink(None)
    assert len(events) == 1
    assert events[0]["provider_invoked"] is False
    assert events[0]["outcome"] == "quota_admission_denied"
