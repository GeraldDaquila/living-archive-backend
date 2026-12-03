import hashlib
import unittest

from scripts.validate_candidate_blind_review_intake import validate_packages


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def arm(answer, provider="bank", model="dynamic-model"):
    return {
        "response": answer, "http_status": 200, "ok": True, "llm_invoked": True,
        "provider": provider, "model": model, "final_response_sha256": digest(answer),\n        "response_provenance": {"llm_invoked": True, "class": "llm"},\n        "route_source": "provider_bank",
        "provider_route_receipt": {
            "verified": True, "invocation_id": "receipt-" + digest(answer)[:8],
            "provider": provider, "model": model, "route_response_present": True,
            "route_response_sha256": digest(answer),
        },
    }


def packages():
    control, treatment = "Real baseline answer.", "Real candidate answer."
    evidence = {
        "provider": "bank", "model": "dynamic-model", "semantic_certification": False,
        "cases": [{
            "case_id": "case-1", "question": "Test question",
            "acceptance": {"passed": True, "capture_integrity_passed": True, "capture_integrity_failures": [], "semantic_application_certified": False},
            "provider": "bank", "model": "dynamic-model",
            "control": arm(control), "treatment": arm(treatment),
        }],
    }
    blind = {"blind": True, "cases": [{
        "case_id": "case-1", "question": "Test question",
        "responses": {"A": treatment, "B": control},
    }]}
    return evidence, blind


class BlindReviewIntakeTests(unittest.TestCase):
    def test_valid_real_receipt_backed_pair_passes_intake_only(self):
        evidence, blind = packages()
        self.assertEqual(validate_packages(evidence, blind), [])

    def test_invalid_capture_acceptance_rejected(self):
        evidence, blind = packages()
        evidence["cases"][0]["acceptance"]["passed"] = False
        self.assertTrue(any("capture_acceptance" in e for e in validate_packages(evidence, blind)))

    def test_placeholder_answer_rejected(self):
        evidence, blind = packages()
        evidence["cases"][0]["control"]["response"] = "Blind answer X sample"
        self.assertTrue(any("placeholder" in e for e in validate_packages(evidence, blind)))

    def test_receipt_hash_mismatch_rejected(self):
        evidence, blind = packages()
        evidence["cases"][0]["treatment"]["provider_route_receipt"]["route_response_sha256"] = "bad"
        self.assertTrue(any("hash_mismatch" in e for e in validate_packages(evidence, blind)))

    def test_provider_or_model_mismatch_rejected(self):
        evidence, blind = packages()
        evidence["cases"][0]["treatment"]["model"] = "other-model"
        self.assertTrue(any("provider_model_mismatch" in e for e in validate_packages(evidence, blind)))

    def test_blind_answers_must_equal_evidence_pair(self):
        evidence, blind = packages()
        blind["cases"][0]["responses"]["A"] = "invented answer"
        self.assertTrue(any("blind_answers_do_not_match" in e for e in validate_packages(evidence, blind)))

    def test_missing_explicit_capture_integrity_rejected(self):\n        evidence, blind = packages()\n        evidence["cases"][0]["acceptance"].pop("capture_integrity_passed")\n        self.assertTrue(any("capture_integrity_not_explicitly_passed" in e for e in validate_packages(evidence, blind)))\n\n    def test_missing_model_generation_provenance_rejected(self):\n        evidence, blind = packages()\n        evidence["cases"][0]["control"].pop("response_provenance")\n        self.assertTrue(any("response_provenance_not_verified" in e for e in validate_packages(evidence, blind)))\n\n    def test_fallback_route_source_rejected(self):\n        evidence, blind = packages()\n        evidence["cases"][0]["treatment"]["route_source"] = "deterministic_recovery"\n        self.assertTrue(any("fallback_or_unverified_route_source" in e for e in validate_packages(evidence, blind)))\n\n    def test_missing_case_or_arm_rejected(self):
        evidence, blind = packages()
        evidence["cases"][0].pop("treatment")
        self.assertTrue(any("treatment" in e for e in validate_packages(evidence, blind)))


if __name__ == "__main__":
    unittest.main()
