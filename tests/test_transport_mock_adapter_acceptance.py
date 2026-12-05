"""Mock adapter-to-acceptance integration contract tests."""
import unittest
from dataclasses import replace

from transport_mock_adapter_acceptance import run_mock_adapter_acceptance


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
        # A transformation is allowed only if exact transformed bytes are
        # declared as extraction output and the bank receives those same bytes.
        result = run_mock_adapter_acceptance(
            "openai", "model-b", b"raw response",
            extracted_bytes=b"parsed canonical payload",
            bank_bytes=b"parsed canonical payload")
        self.assertEqual(result.byte_evidence.output_sha256,
                         __import__("hashlib").sha256(
                             b"parsed canonical payload").hexdigest())

    def test_rejects_string_response_without_encoding_contract(self):
        with self.assertRaises(TypeError):
            run_mock_adapter_acceptance("gemini", "model-c", "text response")

    def test_result_copy_cannot_swap_extracted_bytes_after_acceptance(self):
        result = run_mock_adapter_acceptance("Gemini", "model-a", b"valid")
        with self.assertRaises(ValueError):
            replace(result, extracted_bytes=b"altered-after-acceptance")

    def test_result_copy_cannot_swap_response_bytes_without_binding_update(self):
        result = run_mock_adapter_acceptance("Gemini", "model-a", b"valid")
        with self.assertRaises(ValueError):
            replace(result, response_bytes=b"different-response")

    def test_result_copy_cannot_drop_immutable_event_container(self):
        result = run_mock_adapter_acceptance("Gemini", "model-a", b"valid")
        with self.assertRaises(TypeError):
            replace(result, events=list(result.events))


if __name__ == "__main__":
    unittest.main()
