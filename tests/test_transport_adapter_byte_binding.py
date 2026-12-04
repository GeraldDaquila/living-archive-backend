"""Adversarial tests for explicit raw-response to adapter-output byte binding."""
import unittest

from transport_adapter_byte_binding import (
    bind_adapter_bytes, validate_adapter_byte_binding,
)


class AdapterByteBindingTests(unittest.TestCase):
    def test_exact_response_and_extraction_bytes_validate(self):
        raw = b'{"choices":[{"message":{"content":"answer"}}]}'
        extracted = b"answer"
        binding = bind_adapter_bytes("attempt-1", "Gemini", "model-x", raw,
                                     extracted, transform_id="json-content-v1")
        self.assertTrue(validate_adapter_byte_binding(
            binding, invocation_id="attempt-1", provider="gemini",
            model="model-x", response_bytes=raw, extracted_bytes=extracted,
            transform_id="json-content-v1"))

    def test_changed_raw_response_rejected_even_when_extraction_same(self):
        binding = bind_adapter_bytes("attempt-1", "gemini", "model-x",
                                     b"raw-a", b"answer", transform_id="extract-v1")
        with self.assertRaises(ValueError):
            validate_adapter_byte_binding(
                binding, invocation_id="attempt-1", provider="gemini",
                model="model-x", response_bytes=b"raw-b",
                extracted_bytes=b"answer", transform_id="extract-v1")

    def test_changed_extraction_rejected(self):
        binding = bind_adapter_bytes("attempt-1", "gemini", "model-x",
                                     b"raw", b"answer-a", transform_id="extract-v1")
        with self.assertRaises(ValueError):
            validate_adapter_byte_binding(
                binding, invocation_id="attempt-1", provider="gemini",
                model="model-x", response_bytes=b"raw",
                extracted_bytes=b"answer-b", transform_id="extract-v1")

    def test_transform_identifier_is_part_of_binding(self):
        binding = bind_adapter_bytes("attempt-1", "gemini", "model-x",
                                     b"raw", b"answer", transform_id="extract-v1")
        with self.assertRaises(ValueError):
            validate_adapter_byte_binding(
                binding, invocation_id="attempt-1", provider="gemini",
                model="model-x", response_bytes=b"raw",
                extracted_bytes=b"answer", transform_id="extract-v2")

    def test_identity_cross_binding_rejected(self):
        binding = bind_adapter_bytes("attempt-1", "gemini", "model-x",
                                     b"raw", b"answer", transform_id="extract-v1")
        with self.assertRaises(ValueError):
            validate_adapter_byte_binding(
                binding, invocation_id="attempt-2", provider="gemini",
                model="model-x", response_bytes=b"raw",
                extracted_bytes=b"answer", transform_id="extract-v1")

    def test_text_input_rejected_without_encoding_contract(self):
        with self.assertRaises(TypeError):
            bind_adapter_bytes("attempt-1", "gemini", "model-x",
                              "raw", b"answer", transform_id="extract-v1")


if __name__ == "__main__":
    unittest.main()
