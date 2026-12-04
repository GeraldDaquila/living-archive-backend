"""Deterministic tests for transport-origin attestation primitives."""
import unittest

from transport_origin_attestation import (
    TransportDisposition,
    TransportInvocation,
    preflight_denial,
)


class TransportOriginAttestationTests(unittest.TestCase):
    def test_identity_is_minted_only_at_transport_entry(self):
        call = TransportInvocation("Groq", "model-x")
        self.assertEqual(call.invocation_id, "")
        entered = call.enter()
        self.assertTrue(entered.invocation_id)
        self.assertEqual(entered.provider, "groq")
        self.assertEqual(entered.disposition, TransportDisposition.ENTERED)

    def test_preflight_denial_does_not_mint_transport_identity(self):
        call = TransportInvocation("gemini", "model-y")
        with self.assertRaises(PermissionError):
            preflight_denial("gemini", "model-y")
        self.assertEqual(call.invocation_id, "")

    def test_terminal_event_must_follow_entry_and_preserve_identity(self):
        call = TransportInvocation("workers_ai", "model-z")
        with self.assertRaises(RuntimeError):
            call.finish(TransportDisposition.TIMEOUT)
        entered = call.enter()
        terminal = call.finish(
            TransportDisposition.RESPONSE_RECEIVED,
            response_received=True,
            http_status=200,
        )
        self.assertEqual(terminal.invocation_id, entered.invocation_id)
        self.assertTrue(terminal.response_received)

    def test_timeout_has_identity_but_is_not_success(self):
        call = TransportInvocation("openrouter", "router/free")
        entered = call.enter()
        terminal = call.finish(TransportDisposition.TIMEOUT)
        self.assertEqual(terminal.invocation_id, entered.invocation_id)
        self.assertFalse(terminal.response_received)
        self.assertFalse(terminal.generation_success())

    def test_response_received_is_not_valid_generation_or_bank_acceptance(self):
        call = TransportInvocation("groq", "model-x")
        call.enter()
        terminal = call.finish(
            TransportDisposition.RESPONSE_RECEIVED,
            response_received=True,
            http_status=200,
        )
        self.assertFalse(terminal.generation_success())

    def test_invocation_id_is_single_use(self):
        call = TransportInvocation("gemini", "model-x")
        call.enter()
        with self.assertRaises(RuntimeError):
            call.enter()


if __name__ == "__main__":
    unittest.main()
