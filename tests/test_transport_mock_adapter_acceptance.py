"""Mock adapter-to-acceptance integration contract tests.

This suite is currently an aspirational mock harness: its supporting transport
attestation/output-gate modules are not present in the repository. Skip the
module transparently until that dependency set is implemented; never report
these checks as passing or silently substitute weak local stubs.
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

    def test_rejects_string_response_without_encoding_contract(self):
        with self.assertRaises(TypeError):
            run_mock_adapter_acceptance("gemini", "model-c", "text response")


if __name__ == "__main__":
    unittest.main()
