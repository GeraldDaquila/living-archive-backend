"""Tests for explicit, fail-closed retry winner selection."""
import unittest

from transport_origin_attestation import TransportDisposition, TransportInvocation, TransportPhaseCollector
from transport_attempt_selection import SelectedAttempt, validate_selected_attempt


def history(provider="gemini", model="model-x", ending=TransportDisposition.PARSE_COMPLETE):
    collector = TransportPhaseCollector()
    call = TransportInvocation(provider, model)
    collector.record(call.enter())
    if ending in (TransportDisposition.TIMEOUT, TransportDisposition.NETWORK_ERROR):
        # Model a pre-response terminal failure: no headers/body/decode/parse phases.
        collector.record(call.finish(ending, response_received=False, http_status=None))
    else:
        for phase in (TransportDisposition.RESPONSE_RECEIVED,
                      TransportDisposition.BODY_COMPLETE,
                      TransportDisposition.DECODE_COMPLETE):
            collector.record(call.observe(phase, response_received=True, http_status=200))
        collector.record(call.finish(ending, response_received=True, http_status=200))
    return call, collector.snapshot()


class AttemptSelectionTests(unittest.TestCase):
    def selection(self, call, **overrides):
        values = dict(invocation_id=call.invocation_id, provider=call.provider,
                      model=call.model, selection_reason_code="route_policy_selected")
        values.update(overrides)
        return SelectedAttempt(**values)

    def test_explicit_winner_with_complete_history(self):
        call, events = history()
        self.assertTrue(validate_selected_attempt(events, self.selection(call)))

    def test_rejects_unobserved_winner_id(self):
        call, events = history()
        with self.assertRaises(ValueError):
            validate_selected_attempt(events, self.selection(call, invocation_id="unknown"))

    def test_rejects_provider_model_mismatch(self):
        call, events = history()
        for field, value in (("provider", "groq"), ("model", "other")):
            with self.assertRaises(ValueError):
                validate_selected_attempt(events, self.selection(call, **{field: value}))

    def test_rejects_timeout_attempt_as_winner(self):
        call, events = history(ending=TransportDisposition.TIMEOUT)
        with self.assertRaises(ValueError):
            validate_selected_attempt(events, self.selection(call))

    def test_rejects_empty_reason(self):
        call, events = history()
        with self.assertRaises(ValueError):
            self.selection(call, selection_reason_code=" ")

    def test_success_of_another_retry_does_not_select_it_implicitly(self):
        failed, failed_events = history(ending=TransportDisposition.TIMEOUT)
        winner, winner_events = history(provider="openrouter", model="router/free")
        events = failed_events + winner_events
        self.assertTrue(validate_selected_attempt(events, self.selection(winner)))
        with self.assertRaises(ValueError):
            validate_selected_attempt(events, self.selection(failed))


if __name__ == "__main__":
    unittest.main()
