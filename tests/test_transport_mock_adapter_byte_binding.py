"""Adversarial tests for mock adapter response-to-extraction-to-bank flow."""
import unittest

from transport_mock_adapter_acceptance import run_mock_adapter_acceptance


class MockAdapterByteBindingAcceptanceTests(unittest.TestCase):
    def test_raw_response_is_bound_to_extracted_and_accepted_bytes(self):
        raw = b'{"provider_payload":"answer"}'
        extracted = b"answer"
        result = run_mock_adapter_acceptance(
            "Gemini", "model-x", raw, extracted_bytes=extracted,
            bank_bytes=extracted, transform_id="json-field-v1")
        self.assertEqual(result.adapter_binding.response_sha256,
                         __import__("hashlib").sha256(raw).hexdigest())
        self.assertEqual(result.adapter_binding.extracted_sha256,
                         __import__("hashlib").sha256(extracted).hexdigest())
        self.assertEqual(result.byte_evidence.output_sha256,
                         result.adapter_binding.extracted_sha256)

    def test_provider_bank_changed_bytes_fail_closed(self):
        with self.assertRaises(ValueError):
            run_mock_adapter_acceptance(
                "Gemini", "model-x", b"raw", extracted_bytes=b"answer",
                bank_bytes=b"changed")

    def test_declared_extraction_transform_is_retained(self):
        result = run_mock_adapter_acceptance(
            "Groq", "model-y", b"response", extracted_bytes=b"canonical",
            transform_id="groq-choice-content-v2")
        self.assertEqual(result.adapter_binding.transform_id,
                         "groq-choice-content-v2")

    def test_response_text_is_not_implicitly_encoded(self):
        with self.assertRaises(TypeError):
            run_mock_adapter_acceptance("Gemini", "model-x", "raw text")

    def test_result_return_boundary_rechecks_all_evidence_bindings(self):
        result = run_mock_adapter_acceptance(
            "Gemini", "model-z", b"raw", extracted_bytes=b"canonical",
            bank_bytes=b"canonical", transform_id="json-field-v3")
        self.assertEqual(result.selection.invocation_id, result.acceptance.invocation_id)
        self.assertEqual(result.byte_evidence.output_sha256,
                         result.adapter_binding.extracted_sha256)
        self.assertEqual(result.byte_evidence.output_sha256,
                         result.output.output_sha256)
        self.assertEqual(result.extracted_bytes, b"canonical")

if __name__ == "__main__":
    unittest.main()
