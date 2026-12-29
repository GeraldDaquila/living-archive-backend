"""Offline mock adapter-to-acceptance contract tests.

These tests validate declared lifecycle ordering and byte binding in a mock
harness. They do not authenticate physical provider origin or production
network-adapter behavior; those require separate live adapter instrumentation.
"""
import unittest
from dataclasses import replace

try:
    from transport_mock_adapter_acceptance import run_mock_adapter_acceptance
except ModuleNotFoundError as exc:
    if exc.name in {
        "transport_origin_attestation",
        "transport_output_bytes_evidence",
        "transport_adapter_byte_binding",
        "transport_output_acceptance",
        "transport_attempt_selection",
        "transport_selected_output_gate",
        "transport_selected_output_bytes_gate",
    }:
        raise unittest.SkipTest(
            "mock transport acceptance harness is unavailable: required "
            f"contract module {exc.name!r} is absent; this is an explicit "
            "unimplemented harness, not a passing transport-origin test"
        ) from exc
    raise


class MockAdapterAcceptanceTests(unittest.TestCase):
    def test_same_response_extraction_and_bank_bytes_pass(self):
        result = run_mock_adapter_acceptance(
            "Gemini", "model-a", b'{"output":"mock"}')
        self.assertEqual(result.byte_evidence.byte_length, len(result.extracted_bytes))

    def test_changed_provider_bank_bytes_fail_closed(self):
        with self.assertRaises(ValueError):
            run_mock_adapter_acceptance(
                "Gemini", "model-a", b"response",
                extracted_bytes=b"adapter bytes", bank_bytes=b"altered bank bytes")

    def test_adapter_transformation_is_explicitly_bound(self):
        result = run_mock_adapter_acceptance(
            "openai", "model-b", b"raw response",
            extracted_bytes=b"parsed canonical payload",
            bank_bytes=b"parsed canonical payload")
        self.assertEqual(result.byte_evidence.output_sha256,
                         __import__("hashlib").sha256(
                             b"parsed canonical payload").hexdigest())

    def test_public_result_constructor_revalidates_exact_accepted_bytes(self):
        result = run_mock_adapter_acceptance(
            "openai", "model-x", b"response",
            extracted_bytes=b"canonical bytes", bank_bytes=b"canonical bytes")
        with self.assertRaisesRegex(ValueError, "output bytes evidence"):
            replace(result, extracted_bytes=b"forged replacement")
        with self.assertRaisesRegex(ValueError, "no matching transport attempt"):
            replace(result, events=())

    def test_public_result_constructor_revalidates_response_bytes_and_transform(self):
        result = run_mock_adapter_acceptance(
            "openai", "model-x", b"original response",
            extracted_bytes=b"canonical bytes", bank_bytes=b"canonical bytes",
            transform_id="json-extract-v1")
        with self.assertRaisesRegex(ValueError, "declared transformation"):
            replace(result, response_bytes=b"different response")
        with self.assertRaisesRegex(ValueError, "declared transformation"):
            replace(result, transform_id="different-transform")

    def test_public_result_constructor_rejects_swapped_adapter_binding(self):
        from transport_adapter_byte_binding import bind_adapter_bytes
        result = run_mock_adapter_acceptance(
            "openai", "model-x", b"response",
            extracted_bytes=b"canonical bytes", bank_bytes=b"canonical bytes")
        forged = bind_adapter_bytes(
            result.selection.invocation_id, result.selection.provider,
            result.selection.model, b"other response", result.extracted_bytes,
            transform_id=result.transform_id)
        with self.assertRaisesRegex(ValueError, "declared transformation"):
            replace(result, adapter_binding=forged)

    def test_rejects_string_response_without_encoding_contract(self):
        with self.assertRaises(TypeError):
            run_mock_adapter_acceptance("gemini", "model-c", "text response")


if __name__ == "__main__":
    unittest.main()
