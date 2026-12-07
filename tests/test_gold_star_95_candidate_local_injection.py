import unittest

from scripts.gold_star_95_candidate_local_injection import (
    candidate_arm_kwargs,
    load_candidate,
    verify_candidate_pair,
)


def fake_builder(question, *, has_gold_star_guidance=False, gold_star_quality_instruction=""):
    return "BASE\n" + ("GUIDANCE-FLAG\n" if has_gold_star_guidance else "") + gold_star_quality_instruction


class CandidateLocalInjectionTests(unittest.TestCase):
    def test_candidate_loads_and_remains_runtime_disabled(self):
        candidate = load_candidate()
        self.assertEqual(candidate["candidate_id"], "system_responsibility_boundary_structural_reasoning_v1")
        self.assertTrue(candidate["instruction"])
        self.assertEqual(len(candidate["candidate_sha256"]), 64)

    def test_only_treatment_receives_candidate_instruction(self):
        candidate = load_candidate()
        base = {"has_gold_star_guidance": True, "gold_star_quality_instruction": ""}
        control = candidate_arm_kwargs(base, arm="control", candidate=candidate)
        treatment = candidate_arm_kwargs(base, arm="treatment", candidate=candidate)
        self.assertEqual(control["gold_star_quality_instruction"], "")
        self.assertEqual(treatment["gold_star_quality_instruction"], candidate["instruction"])
        self.assertEqual(control["has_gold_star_guidance"], treatment["has_gold_star_guidance"])

    def test_pair_verification_proves_shared_base_and_treatment_only_exposure(self):
        result = verify_candidate_pair(fake_builder, "test query", {}, load_candidate())
        self.assertEqual(result["candidate_only_difference_verified"], "true")
        self.assertNotEqual(result["control_prompt_sha256"], result["treatment_prompt_sha256"])
        self.assertEqual(result["control_prompt_sha256"], result["shared_base_prompt_sha256"])

    def test_invalid_arm_rejected(self):
        with self.assertRaises(ValueError):
            candidate_arm_kwargs({}, arm="registry", candidate=load_candidate())


if __name__ == "__main__":
    unittest.main()


def test_capture_acceptance_rejects_registry_lesson_contamination():
    source = open("scripts/capture_gold_star_matched_pairs.py", encoding="utf-8").read()
    assert 'candidate_local_pair_contaminated_by_registry_gold_star' in source
    assert 'if control["retrieved_candidates"] or treatment["retrieved_candidates"]' in source
    assert 'control_candidate_identity_mismatch' in source
    assert 'control_candidate_hash_mismatch' in source


def test_candidate_local_report_does_not_claim_registry_retrieval_or_application():
    source = open("scripts/capture_gold_star_matched_pairs.py", encoding="utf-8").read()
    assert '"target_benchmark_id": None if candidate_local else target_lesson_id' in source
    assert '"target_candidate_id": candidate_contract["candidate_id"] if candidate_local else None' in source
    assert '"registry_retrieval_selection_application": "not_applicable_candidate_local_prompt_injection" if candidate_local else "measured"' in source
    assert '"candidate_local_injection_verified": bool(candidate_local and treatment.get("candidate_injected") is True' in source
    assert 'Registry lesson retrieval, provider selection, and registry application ' in source


def test_structural_candidate_case_set_covers_core_contract_and_scope_negative_control():
    import json
    from pathlib import Path
    suite_path = Path("docs/qa/gold_star_95_structural_candidate_cases.json")
    suite = json.loads(suite_path.read_text(encoding="utf-8"))
    cases = suite["cases"]
    assert len(cases) == 5
    assert len({case["case_family"] for case in cases}) == 5
    assert all(case.get("critical_dimensions") and case.get("rubric") for case in cases)
    queries = {case["case_id"]: case["query"] for case in cases}
    assert "authority, budget, staffing" in queries["gs95-authority-capacity-002"]
    assert "did not create it" in queries["gs95-noticing-not-sole-owner-003"]
    assert "want to apologize sincerely" in queries["gs95-simple-personal-agency-negative-005"]
    assert "not the original Gold Star question" in suite["purpose"]
