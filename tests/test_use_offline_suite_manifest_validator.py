import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path("scripts/validate_use_offline_suite_manifest.py")
SPEC = importlib.util.spec_from_file_location("manifest_validator", SCRIPT)
validator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(validator)


def valid_manifest():
    return {
        "schema_version": "1.0.0",
        "rules": {"fail_closed": "missing/skip/failure blocks green"},
        "suites": [{
            "id": "suite-a",
            "domain": "example",
            "source_workflow": ".github/workflows/example.yml",
            "commands": ["python -m unittest"],
            "timeout_minutes": 5,
            "mandatory_for_offline_pilot": True,
            "status": "not-yet-run-by-candidate-gate",
            "scope": "local-only",
            "evidence": "candidate-bound report",
        }],
    }


class ManifestValidatorTests(unittest.TestCase):
    def test_valid_manifest_passes_structure(self):
        self.assertEqual(validator.validate_manifest(valid_manifest()), [])

    def test_duplicate_ids_fail(self):
        data = valid_manifest()
        data["suites"].append(dict(data["suites"][0]))
        self.assertTrue(any("duplicate suite id" in e for e in validator.validate_manifest(data)))

    def test_missing_commands_fail(self):
        data = valid_manifest()
        data["suites"][0]["commands"] = []
        self.assertTrue(any("commands" in e for e in validator.validate_manifest(data)))

    def test_missing_timeout_fails(self):
        data = valid_manifest()
        data["suites"][0]["timeout_minutes"] = 0
        self.assertTrue(any("timeout_minutes" in e for e in validator.validate_manifest(data)))

    def test_missing_fail_closed_rule_fails(self):
        data = valid_manifest()
        data["rules"] = {}
        self.assertTrue(any("fail_closed" in e for e in validator.validate_manifest(data)))

    def test_missing_mandatory_evidence_blocks(self):
        self.assertEqual(validator.aggregate({}, {"suite-a"}), "FAIL_CLOSED")

    def test_skipped_mandatory_suite_blocks(self):
        self.assertEqual(validator.aggregate({"suite-a": "SKIPPED"}, {"suite-a"}), "FAIL_CLOSED")

    def test_pending_mandatory_suite_blocks(self):
        self.assertEqual(validator.aggregate({"suite-a": "PENDING"}, {"suite-a"}), "FAIL_CLOSED")

    def test_failed_mandatory_suite_blocks(self):
        self.assertEqual(validator.aggregate({"suite-a": "FAIL"}, {"suite-a"}), "FAIL_CLOSED")

    def test_timeout_mandatory_suite_blocks(self):
        self.assertEqual(validator.aggregate({"suite-a": "TIMEOUT"}, {"suite-a"}), "FAIL_CLOSED")

    def test_unknown_state_blocks(self):
        self.assertEqual(validator.aggregate({"suite-a": "GREENISH"}, {"suite-a"}), "FAIL_CLOSED")

    def test_all_mandatory_pass_returns_pass(self):
        self.assertEqual(validator.aggregate({"suite-a": "PASS"}, {"suite-a"}), "PASS")


    def test_manifest_selects_mandatory_pilot_ids(self):
        self.assertEqual(validator.mandatory_suite_ids(valid_manifest()), {"suite-a"})

    def test_complete_candidate_bound_evidence_passes(self):
        sha = "a" * 40
        evidence = {"candidate_sha": sha, "results": {"suite-a": {
            "status": "PASS", "candidate_sha": sha, "run_id": 123,
            "completed_at": "2026-12-04T12:00:00Z"}}}
        self.assertEqual(validator.validate_evidence(valid_manifest(), evidence, sha), [])

    def test_stale_candidate_sha_fails(self):
        sha = "a" * 40
        evidence = {"candidate_sha": "b" * 40, "results": {"suite-a": {
            "status": "PASS", "candidate_sha": sha, "run_id": 1,
            "completed_at": "now"}}}
        self.assertTrue(validator.validate_evidence(valid_manifest(), evidence, sha))

    def test_missing_mandatory_record_fails(self):
        self.assertTrue(validator.validate_evidence(valid_manifest(),
            {"candidate_sha": "a" * 40, "results": {}}, "a" * 40))

    def test_skipped_suite_fails(self):
        sha = "a" * 40
        evidence = {"candidate_sha": sha, "results": {"suite-a": {
            "status": "SKIPPED", "candidate_sha": sha, "run_id": 1,
            "completed_at": "now"}}}
        self.assertTrue(validator.validate_evidence(valid_manifest(), evidence, sha))

    def test_unknown_suite_record_fails(self):
        sha = "a" * 40
        evidence = {"candidate_sha": sha, "results": {"suite-a": {
            "status": "PASS", "candidate_sha": sha, "run_id": 1,
            "completed_at": "now"}, "unlisted": {"status": "PASS"}}}
        self.assertTrue(validator.validate_evidence(valid_manifest(), evidence, sha))

    def test_missing_run_id_fails(self):
        sha = "a" * 40
        evidence = {"candidate_sha": sha, "results": {"suite-a": {
            "status": "PASS", "candidate_sha": sha, "completed_at": "now"}}}
        self.assertTrue(validator.validate_evidence(valid_manifest(), evidence, sha))


    def test_placeholder_commands_fail_manifest(self):
        data = valid_manifest()
        data["suites"][0]["commands"] = ["pytest -q [workflow-listed tests]"]
        self.assertTrue(any("placeholder" in e for e in validator.validate_manifest(data)))

    def test_duplicate_commands_fail_manifest(self):
        data = valid_manifest()
        data["suites"][0]["commands"] = ["pytest -q", "pytest -q"]
        self.assertTrue(any("duplicate command" in e for e in validator.validate_manifest(data)))

if __name__ == "__main__":
    unittest.main()
