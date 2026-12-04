"""Adversarial tests for combined selected-attempt/output acceptance gate."""
import unittest

from transport_origin_attestation import TransportDisposition, TransportInvocation, TransportPhaseCollector
from transport_attempt_selection import SelectedAttempt
from transport_output_acceptance import OutputAcceptance
from transport_selected_output_gate import SelectedOutput, validate_selected_output


def fixture():
    collector = TransportPhaseCollector()
    call = TransportInvocation("gemini", "model-x")
    collector.record(call.enter())
    for phase in (TransportDisposition.RESPONSE_RECEIVED,
                  TransportDisposition.BODY_COMPLETE,
                  TransportDisposition.DECODE_COMPLETE):
        collector.record(call.observe(phase, response_received=True, http_status=200))
    collector.record(call.finish(TransportDisposition.PARSE_COMPLETE,
                                 response_received=True, http_status=200))
    events = collector.snapshot()
    selection = SelectedAttempt(call.invocation_id, call.provider, call.model, "route_policy_selected")
    acceptance = OutputAcceptance(call.invocation_id, call.provider, call.model,
                                  "b" * 64, True, True)
    output = SelectedOutput(call.invocation_id, call.provider, call.model, "b" * 64)
    return events, selection, acceptance, output


class CombinedSelectedOutputGateTests(unittest.TestCase):
    def test_valid_same_attempt_and_digest(self):
        events, selection, acceptance, output = fixture()
        self.assertTrue(validate_selected_output(events, selection, acceptance, output))

    def test_rejects_acceptance_from_other_attempt(self):
        events, selection, acceptance, output = fixture()
        acceptance = OutputAcceptance("other", acceptance.provider, acceptance.model,
                                      acceptance.output_sha256, True, True)
        with self.assertRaises(ValueError):
            validate_selected_output(events, selection, acceptance, output)

    def test_rejects_output_from_other_provider_or_model(self):
        events, selection, acceptance, output = fixture()
        output = SelectedOutput(output.invocation_id, "openrouter", output.model,
                                output.output_sha256)
        with self.assertRaises(ValueError):
            validate_selected_output(events, selection, acceptance, output)

    def test_rejects_digest_mismatch(self):
        events, selection, acceptance, output = fixture()
        output = SelectedOutput(output.invocation_id, output.provider, output.model,
                                "c" * 64)
        with self.assertRaises(ValueError):
            validate_selected_output(events, selection, acceptance, output)

    def test_rejects_invalid_digest_length(self):
        events, selection, acceptance, output = fixture()
        with self.assertRaises(ValueError):
            SelectedOutput(output.invocation_id, output.provider, output.model, "short")

    def test_rejects_non_hex_or_uppercase_digest(self):
        events, selection, acceptance, output = fixture()
        for digest in ("g" * 64, "A" * 64):
            with self.subTest(digest=digest), self.assertRaises(ValueError):
                SelectedOutput(output.invocation_id, output.provider, output.model, digest)


if __name__ == "__main__":
    unittest.main()
