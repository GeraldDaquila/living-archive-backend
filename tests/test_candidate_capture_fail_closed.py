import asyncio
import json
import tempfile
import unittest
from pathlib import Path

from scripts.capture_stewardship_paternalism_candidate_pairs import (
    fail_closed_request_arm,
    validate_capture_arm,
)


def valid_arm():
    answer = "A verified model answer."
    from scripts.capture_gold_star_matched_pairs import _sha256
    digest = _sha256(answer)
    return {
        "http_status": 200,
        "ok": True,
        "response": answer,
        "final_response_sha256": digest,
        "llm_invoked": True,
        "provider": "provider-bank-x",
        "model": "model-y",
        "response_provenance": {"llm_invoked": True, "class": "llm"},
        "route_source": "provider_bank",
        "provider_route_receipt": {
            "verified": True,
            "invocation_id": "inv-123",
            "provider": "provider-bank-x",
            "model": "model-y",
            "route_response_present": True,
            "route_response_sha256": digest,
        },
    }


class CandidateCaptureFailClosedTests(unittest.TestCase):
    def test_receipt_backed_exact_lane_passes(self):
        self.assertEqual(
            validate_capture_arm(valid_arm(), provider="provider-bank-x", model="model-y"),
            [],
        )

    def test_503_or_fallback_is_rejected(self):
        result = valid_arm()
        result.update(http_status=503, ok=False, llm_invoked=False, provider="", model="")
        result["provider_route_receipt"]["verified"] = False
        self.assertTrue(validate_capture_arm(result, provider="provider-bank-x", model="model-y"))

    def test_lane_switch_or_answer_substitution_is_rejected(self):
        result = valid_arm()
        result["model"] = "sibling-model"
        result["response"] = "A fallback answer."
        self.assertTrue(validate_capture_arm(result, provider="provider-bank-x", model="model-y"))

    def test_invalid_first_arm_writes_diagnostic_and_stops_before_next_call(self):
        calls = []

        async def mocked_paid_arm(*args):
            calls.append("paid-call-1")
            result = valid_arm()
            result.update(http_status=503, ok=False, llm_invoked=False)
            result["provider_route_receipt"]["verified"] = False
            return result

        async def exercise():
            with tempfile.TemporaryDirectory() as directory:
                with self.assertRaisesRegex(RuntimeError, "no further provider calls"):
                    await fail_closed_request_arm(
                        mocked_paid_arm, None, None, "provider-bank-x", "model-y",
                        "case query", "control", 10, Path(directory),
                    )
                diagnostic = json.loads((Path(directory) / "capture-invalid.json").read_text())
                self.assertEqual(diagnostic["status"], "CAPTURE_INVALID")
                self.assertFalse(diagnostic["blind_review_package_permitted"])
                self.assertEqual(diagnostic["paid_calls_after_invalid_arm"], 0)
                # The capture loop never receives a successful arm to proceed with.
                self.assertEqual(calls, ["paid-call-1"])

        asyncio.run(exercise())


if __name__ == "__main__":
    unittest.main()
