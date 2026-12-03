"""Regression tests for opt-in provider-boundary attribution receipts."""
import provider_bank


class _Reservation:
    def settle_output(self, result):
        return None

    def release(self):
        return None


def test_provider_boundary_sink_records_invoked_provider_and_model(monkeypatch):
    events = []
    provider_bank.set_provider_boundary_diagnostic_sink(events.append)
    monkeypatch.setattr(provider_bank, "reserve_provider_call", lambda *args: _Reservation())
    monkeypatch.setattr(provider_bank, "_call", lambda *args, **kwargs: "synthetic provider answer")
    try:
        result = provider_bank._quota_guarded_call(
            None, {"provider": "qa-provider", "model": "qa-model"},
            [{"role": "user", "content": "synthetic"}], 32, operation="qa_capture",
        )
    finally:
        provider_bank.set_provider_boundary_diagnostic_sink(None)

    assert result == "synthetic provider answer"
    assert events[0]["provider_invoked"] is True
    assert events[0]["provider"] == "qa-provider"
    assert events[0]["model"] == "qa-model"
    assert events[0]["outcome"] == "attempt_started"
    assert events[-1]["outcome"] == "provider_response"
    assert events[-1]["fallback_reason"] is None
    assert "content" not in events[0]


def test_provider_boundary_sink_records_pretransport_quota_denial(monkeypatch):
    events = []
    provider_bank.set_provider_boundary_diagnostic_sink(events.append)

    class Denied(Exception):
        reason = "tpm_budget"

    monkeypatch.setattr(provider_bank, "reserve_provider_call", lambda *args: (_ for _ in ()).throw(
        provider_bank.QuotaAdmissionDenied("qa-provider", "qa-model", "tpm_budget")
    ))
    try:
        try:
            provider_bank._quota_guarded_call(
                None, {"provider": "qa-provider", "model": "qa-model"},
                [{"role": "user", "content": "synthetic"}], 32, operation="qa_capture",
            )
        except provider_bank.QuotaAdmissionDenied:
            pass
        else:
            raise AssertionError("quota denial must propagate")
    finally:
        provider_bank.set_provider_boundary_diagnostic_sink(None)

    assert len(events) == 1
    assert events[0]["provider_invoked"] is False
    assert events[0]["provider"] == "qa-provider"
    assert events[0]["model"] == "qa-model"
    assert events[0]["outcome"] == "quota_admission_denied"
    assert events[0]["fallback_reason"] == "tpm_budget"


def test_diagnostic_sink_getter_allows_exact_prior_observer_restore():
    prior = lambda record: None
    temporary = lambda record: None
    provider_bank.set_provider_boundary_diagnostic_sink(prior)
    assert provider_bank.get_provider_boundary_diagnostic_sink() is prior
    provider_bank.set_provider_boundary_diagnostic_sink(temporary)
    assert provider_bank.get_provider_boundary_diagnostic_sink() is temporary
    provider_bank.set_provider_boundary_diagnostic_sink(prior)
    assert provider_bank.get_provider_boundary_diagnostic_sink() is prior
    provider_bank.set_provider_boundary_diagnostic_sink(None)



def test_diagnostic_sink_exception_does_not_change_provider_result(monkeypatch):
    provider_bank.set_provider_boundary_diagnostic_sink(
        lambda record: (_ for _ in ()).throw(RuntimeError("observer failure"))
    )
    monkeypatch.setattr(provider_bank, "reserve_provider_call", lambda *args: _Reservation())
    monkeypatch.setattr(provider_bank, "_call", lambda *args, **kwargs: "provider answer")
    try:
        result = provider_bank._quota_guarded_call(
            None, {"provider": "qa-provider", "model": "qa-model"},
            [{"role": "user", "content": "synthetic"}], 32, operation="qa_capture",
        )
    finally:
        provider_bank.set_provider_boundary_diagnostic_sink(None)
    assert result == "provider answer"


def test_unrecognized_quota_reason_is_normalized_to_bounded_code(monkeypatch, capsys):
    events = []
    provider_bank.set_provider_boundary_diagnostic_sink(events.append)
    monkeypatch.setattr(
        provider_bank, "reserve_provider_call",
        lambda *args: (_ for _ in ()).throw(
            provider_bank.QuotaAdmissionDenied(
                "qa-provider", "qa-model", "secret-or-unbounded-internal-detail"
            )
        ),
    )
    try:
        try:
            provider_bank._quota_guarded_call(
                None, {"provider": "qa-provider", "model": "qa-model"},
                [{"role": "user", "content": "synthetic"}], 32, operation="qa_capture",
            )
        except provider_bank.QuotaAdmissionDenied:
            pass
        else:
            raise AssertionError("quota denial must propagate")
    finally:
        provider_bank.set_provider_boundary_diagnostic_sink(None)
    assert events[0]["fallback_reason"] == "quota_denied"
    assert "secret-or-unbounded-internal-detail" not in str(events)
    log_output = capsys.readouterr().out
    assert "reason=quota_denied" in log_output
    assert "secret-or-unbounded-internal-detail" not in log_output


def test_legacy_budget_exhausted_codes_map_to_bounded_reason(monkeypatch, capsys):
    events = []
    provider_bank.set_provider_boundary_diagnostic_sink(events.append)
    monkeypatch.setattr(
        provider_bank, "reserve_provider_call",
        lambda *args: (_ for _ in ()).throw(
            provider_bank.QuotaAdmissionDenied(
                "qa-provider", "qa-model", "tpm_budget_exhausted"
            )
        ),
    )
    try:
        try:
            provider_bank._quota_guarded_call(
                None, {"provider": "qa-provider", "model": "qa-model"},
                [{"role": "user", "content": "synthetic"}], 32, operation="qa_capture",
            )
        except provider_bank.QuotaAdmissionDenied:
            pass
        else:
            raise AssertionError("quota denial must propagate")
    finally:
        provider_bank.set_provider_boundary_diagnostic_sink(None)
    assert events[0]["fallback_reason"] == "tpm_budget"
    assert "reason=tpm_budget" in capsys.readouterr().out
