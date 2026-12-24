"""Executable byte-level tests for visitor trace privacy redaction."""
import json
import unittest

from visitor_trace_privacy import sanitize_visitor_payload, encode_visitor_json


class VisitorTracePrivacyBehavior(unittest.TestCase):
    def test_all_internal_trace_fields_absent_from_serialized_response_bytes(self):
        internal_fields = (
            "_gold_star_adjudication_trace",
            "_gold_star_provider_candidate_matches_payload",
            "_gold_star_baseline_state",
            "_gold_star_baseline_version",
            "_gold_star_baseline_integrity_floor",
            "_gold_star_enrichment_integrity_floor",
            "_gold_star_baseline_preservation",
            "_gold_star_enrichment_admission",
            "_gold_star_final_candidate_floor",
            "provider_route_trace",
        )
        candidate = {
            "ok": True,
            "response": "Synthetic safe answer",
            "request_correlation_id": "opaque-correlation",
            "response_provenance": {"class": "synthetic"},
            "build_provenance": {"version": "test-build"},
            **{field: {"internal": True} for field in internal_fields},
        }
        encoded = encode_visitor_json(candidate)
        decoded = json.loads(encoded.decode("utf-8"))
        self.assertEqual(decoded["response"], "Synthetic safe answer")
        self.assertEqual(decoded["request_correlation_id"], "opaque-correlation")
        self.assertEqual(decoded["response_provenance"], {"class": "synthetic"})
        self.assertEqual(decoded["build_provenance"], {"version": "test-build"})
        for field in internal_fields:
            self.assertNotIn(field.encode("utf-8"), encoded)
            self.assertNotIn(field, decoded)

    def test_input_payload_is_not_mutated(self):
        original = {"ok": True, "provider_route_trace": {"internal": True}}
        safe = sanitize_visitor_payload(original)
        self.assertIn("provider_route_trace", original)
        self.assertNotIn("provider_route_trace", safe)

    def test_non_dict_payload_is_passed_through(self):
        self.assertEqual(sanitize_visitor_payload("payload"), "payload")
        self.assertEqual(sanitize_visitor_payload(None), None)


if __name__ == "__main__":
    unittest.main()
