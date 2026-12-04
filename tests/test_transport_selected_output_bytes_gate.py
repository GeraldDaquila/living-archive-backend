"""Adversarial tests for exact-byte selected output acceptance."""
import unittest
from transport_origin_attestation import (
    TransportDisposition, TransportInvocation, TransportPhaseCollector,
)
from transport_attempt_selection import SelectedAttempt
from transport_output_acceptance import OutputAcceptance
from transport_output_bytes_evidence import attest_output_bytes
from transport_selected_output_gate import SelectedOutput
from transport_selected_output_bytes_gate import validate_selected_output_bytes


def fixture(payload=b'{"ok":true}'):
    collector = TransportPhaseCollector()
    invocation = TransportInvocation("gemini", "model-a")
    collector.record(invocation.enter())
    for phase in (TransportDisposition.RESPONSE_RECEIVED,
                  TransportDisposition.BODY_COMPLETE,
                  TransportDisposition.DECODE_COMPLETE):
        collector.record(invocation.observe(
            phase, response_received=True, http_status=200))
    collector.record(invocation.finish(
        TransportDisposition.PARSE_COMPLETE, response_received=True, http_status=200))
    events = collector.snapshot()
    selection = SelectedAttempt(invocation.invocation_id, invocation.provider,
                                invocation.model, "route_policy_selected")
    evidence = attest_output_bytes(invocation.invocation_id, invocation.provider,
                                   invocation.model, payload)
    acceptance = OutputAcceptance(invocation.invocation_id, invocation.provider,
                                  invocation.model, evidence.output_sha256, True, True)
    output = SelectedOutput(invocation.invocation_id, invocation.provider,
                            invocation.model, evidence.output_sha256)
    return events, selection, acceptance, output, evidence, payload


class SelectedOutputBytesGateTests(unittest.TestCase):
    def test_accepts_digest_recomputed_from_exact_bytes(self):
        args = fixture()
        self.assertTrue(validate_selected_output_bytes(*args))

    def test_rejects_changed_bytes_after_digest_creation(self):
        events, selection, acceptance, output, evidence, payload = fixture()
        with self.assertRaises(ValueError):
            validate_selected_output_bytes(
                events, selection, acceptance, output, evidence, payload + b"changed")

    def test_rejects_fabricated_output_digest(self):
        events, selection, acceptance, output, evidence, payload = fixture()
        fake = SelectedOutput(output.invocation_id, output.provider, output.model,
                              "f" * 64)
        fake_acceptance = OutputAcceptance(
            acceptance.invocation_id, acceptance.provider, acceptance.model,
            "f" * 64, True, True)
        with self.assertRaises(ValueError):
            validate_selected_output_bytes(
                events, selection, fake_acceptance, fake, evidence, payload)

    def test_rejects_cross_invocation_byte_evidence(self):
        events, selection, acceptance, output, evidence, payload = fixture()
        evidence = attest_output_bytes("other-id", selection.provider,
                                       selection.model, payload)
        with self.assertRaises(ValueError):
            validate_selected_output_bytes(
                events, selection, acceptance, output, evidence, payload)

    def test_rejects_non_bytes_payload(self):
        events, selection, acceptance, output, evidence, payload = fixture()
        with self.assertRaises(TypeError):
            validate_selected_output_bytes(
                events, selection, acceptance, output, evidence, payload.decode())


if __name__ == "__main__":
    unittest.main()
