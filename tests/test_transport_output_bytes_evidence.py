"""Tests for computed exact-byte output evidence."""
import hashlib
import unittest

from transport_output_bytes_evidence import (
    OutputBytesEvidence, attest_output_bytes, validate_output_bytes_evidence,
)


class OutputBytesEvidenceTests(unittest.TestCase):
    def test_digest_is_computed_from_exact_bytes(self):
        payload = b'{"answer":"grounded"}'
        evidence = attest_output_bytes("invoke-1", "Gemini", "model-x", payload)
        self.assertEqual(evidence.output_sha256, hashlib.sha256(payload).hexdigest())
        self.assertEqual(evidence.byte_length, len(payload))
        self.assertEqual(evidence.provider, "gemini")

    def test_acceptance_recomputes_same_bytes_and_identity(self):
        payload = b"exact output bytes\x00"
        evidence = attest_output_bytes("invoke-2", "openai", "model-y", payload)
        self.assertTrue(validate_output_bytes_evidence(
            evidence, invocation_id="invoke-2", provider="openai",
            model="model-y", output_bytes=payload))

    def test_rejects_byte_change(self):
        evidence = attest_output_bytes("invoke-3", "gemini", "model-x", b"one")
        with self.assertRaises(ValueError):
            validate_output_bytes_evidence(
                evidence, invocation_id="invoke-3", provider="gemini",
                model="model-x", output_bytes=b"two")

    def test_rejects_identity_cross_binding(self):
        evidence = attest_output_bytes("invoke-4", "gemini", "model-x", b"payload")
        with self.assertRaises(ValueError):
            validate_output_bytes_evidence(
                evidence, invocation_id="invoke-4", provider="openrouter",
                model="model-x", output_bytes=b"payload")

    def test_rejects_string_and_mutable_buffer_coercion(self):
        for value in ("payload", bytearray(b"payload")):
            with self.assertRaises(TypeError):
                attest_output_bytes("invoke-5", "gemini", "model-x", value)

    def test_rejects_forged_digest_and_negative_length_on_record_construction(self):
        with self.assertRaises(ValueError):
            OutputBytesEvidence("invoke", "gemini", "model", 1, "not-a-digest")
        with self.assertRaises(ValueError):
            OutputBytesEvidence("invoke", "gemini", "model", -1,
                                hashlib.sha256(b"").hexdigest())

    def test_evidence_record_is_immutable_and_validated(self):
        evidence = attest_output_bytes("invoke-6", "gemini", "model-x", b"")
        self.assertIsInstance(evidence, OutputBytesEvidence)
        self.assertEqual(evidence.byte_length, 0)
        self.assertEqual(len(evidence.output_sha256), 64)


if __name__ == "__main__":
    unittest.main()
