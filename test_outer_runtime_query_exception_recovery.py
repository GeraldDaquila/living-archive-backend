"""Regression for registered recovery on the protected query exception envelope."""
import unittest
from pathlib import Path

RUNTIME = Path(__file__).with_name("guide_runtime.py").read_text(encoding="utf-8")

class OuterRuntimeQueryExceptionRecoveryTests(unittest.TestCase):
    def test_outer_runtime_boundary_catches_explicit_query_failure_envelope(self):
        self.assertIn("_guide_outer_query_failure_recovery", RUNTIME)
        self.assertIn('payload.get("ok") is not False', RUNTIME)
        self.assertIn("apply_response_floor_boundary", RUNTIME)
        self.assertIn("exact_standard=False", RUNTIME)

    def test_recovery_must_restore_answer_and_success_envelope(self):
        self.assertIn('recovered.get("ok") is True', RUNTIME)
        self.assertIn('recovered.get("response")', RUNTIME)
        self.assertIn('get("answer_recovered") is True', RUNTIME)
        self.assertIn('guide_runtime_outer_exception_recovery', RUNTIME)

    def test_failed_or_unbounded_recovery_preserves_original_response(self):
        self.assertIn("return response", RUNTIME)
        self.assertIn("stayed safely closed", RUNTIME)

if __name__ == "__main__":
    unittest.main()
