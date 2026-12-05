"""Adversarial tests for the isolated output-acceptance contract."""
import unittest

from transport_origin_attestation import TransportDisposition, TransportInvocation
from transport_origin_attestation import TransportPhaseCollector
from transport_output_acceptance import OutputAcceptance, validate_output_acceptance
from transport_attempt_selection import SelectedAttempt, validate_selected_attempt


class OutputAcceptanceContractTests(unittest.TestCase):
    def lifecycle(self, provider="gemini", model="model-x"):
        collector = TransportPhaseCollector()
        call = TransportInvocation(provider, model)
        collector.record(call.enter())
        for phase in (TransportDisposition.RESPONSE_RECEIVED,
                      TransportDisposition.BODY_COMPLETE,
                      TransportDisposition.DECODE_COMPLETE):
            collector.record(call.observe(phase, response_received=True, http_status=200))
        collector.record(call.finish(TransportDisposition.PARSE_COMPLETE,
                                     response_received=True, http_status=200))
        return call, collector.snapshot()

    def acceptance(self, call, **overrides):
        values = dict(invocation_id=call.invocation_id, provider=call.provider,
                      model=call.model, output_sha256="a" * 64,
                      adapter_extraction_complete=True, provider_bank_accepted=True)
        values.update(overrides)
        return OutputAcceptance(**values)

    def test_matching_parse_extract_acceptance_is_valid(self):
        call, events = self.lifecycle()
        self.assertTrue(validate_output_acceptance(events, self.acceptance(call)))

    def test_rejects_unmatched_invocation_id(self):
        call, events = self.lifecycle()
        with self.assertRaises(ValueError):
            validate_output_acceptance(events, self.acceptance(call, invocation_id="other"))

    def test_rejects_provider_or_model_cross_binding(self):
        call, events = self.lifecycle()
        for field, value in (("provider", "openai"), ("model", "wrong")):
            with self.assertRaises(ValueError):
                validate_output_acceptance(events, self.acceptance(call, **{field: value}))

    def test_rejects_incomplete_adapter_extraction(self):
        call, events = self.lifecycle()
        with self.assertRaises(ValueError):
            validate_output_acceptance(events, self.acceptance(call, adapter_extraction_complete=False))

    def test_rejects_provider_bank_nonacceptance(self):
        call, events = self.lifecycle()
        with self.assertRaises(ValueError):
            validate_output_acceptance(events, self.acceptance(call, provider_bank_accepted=False))

    def test_rejects_transport_failure_or_incomplete_phase_history(self):
        collector = TransportPhaseCollector()
        call = TransportInvocation("gemini", "model-x")
        collector.record(call.enter())
        collector.record(call.finish(TransportDisposition.TIMEOUT))
        with self.assertRaises(ValueError):
            validate_output_acceptance(collector.snapshot(), self.acceptance(call))

    def test_rejects_extra_or_duplicate_phase_events(self):
        call, events = self.lifecycle()
        with self.assertRaises(ValueError):
            validate_output_acceptance(events + (events[-1],), self.acceptance(call))

    def test_rejects_malformed_digest_and_boolean_coercion(self):
        call, events = self.lifecycle()
        with self.assertRaises(ValueError):
            self.acceptance(call, output_sha256="not-a-digest")
        with self.assertRaises(TypeError):
            self.acceptance(call, provider_bank_accepted=1)

    def test_characterizes_digest_and_acceptance_flags_as_caller_declarations(self):
        # The validator has no parsed/output byte argument and no Provider Bank
        # receipt input. These fields are accepted as caller declarations when
        # they are syntactically valid and true; this is not byte verification.
        call, events = self.lifecycle()
        claimed_digest = "f" * 64
        record = self.acceptance(
            call, output_sha256=claimed_digest,
            adapter_extraction_complete=True, provider_bank_accepted=True)
        self.assertTrue(validate_output_acceptance(events, record))
        self.assertEqual(record.output_sha256, claimed_digest)

    def test_rejects_acceptance_from_another_retry_attempt(self):
        first, first_events = self.lifecycle()
        second, second_events = self.lifecycle(provider="openrouter", model="router/free")
        with self.assertRaises(ValueError):
            validate_output_acceptance(first_events + second_events,
                                       self.acceptance(second, invocation_id=first.invocation_id,
                                                      provider=second.provider, model=second.model))

    def test_characterizes_acceptance_gate_not_bound_to_declared_retry_winner(self):
        # Selection and acceptance are separate APIs: the winner gate can select
        # one attempt, while output acceptance independently validates another
        # successful attempt from the same supplied event collection. A future
        # integration must bind acceptance.invocation_id to SelectedAttempt.
        selected, selected_events = self.lifecycle(provider="gemini", model="winner-model")
        other, other_events = self.lifecycle(provider="openrouter", model="fallback-model")
        all_events = selected_events + other_events
        declared_winner = SelectedAttempt(
            selected.invocation_id, selected.provider, selected.model,
            "route_policy_selected")
        self.assertTrue(validate_selected_attempt(all_events, declared_winner))
        other_acceptance = self.acceptance(other)
        self.assertTrue(validate_output_acceptance(all_events, other_acceptance))
        self.assertNotEqual(other_acceptance.invocation_id, declared_winner.invocation_id)


if __name__ == "__main__":
    unittest.main()
