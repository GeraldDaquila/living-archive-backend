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
        "rules": {"fail_closed": True},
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


def valid_evidence(sha="a" * 40):
    return {
        "candidate_sha": sha,
        "results": {
            "suite-a": {
                "status": "PASS",
                "candidate_sha": sha,
                "run_id": 123,
                "completed_at": "2026-12-04T12:00:00Z",
                "commands": [{
                    "command": "python -m unittest",
                    "status": "PASS",
                    "exit_code": 0,
                }],
            }
        },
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

    def test_boolean_timeout_is_not_integer(self):
        data = valid_manifest()
        data["suites"][0]["timeout_minutes"] = True
        self.assertTrue(any("timeout_minutes" in e for e in validator.validate_manifest(data)))

    def test_missing_fail_closed_rule_fails(self):
        data = valid_manifest()
        data["rules"] = {}
        self.assertTrue(any("fail_closed" in e for e in validator.validate_manifest(data)))

    def test_non_boolean_or_false_fail_closed_rule_fails(self):
        for value in (False, "yes", 1, None):
            data = valid_manifest()
            data["rules"]["fail_closed"] = value
            self.assertTrue(any("fail_closed must be literal true" in e
                                for e in validator.validate_manifest(data)))

    def test_non_boolean_pilot_scope_fails_even_without_full_scope_field(self):
        data = valid_manifest()
        data["suites"][0]["mandatory_for_offline_pilot"] = "yes"
        self.assertTrue(any("mandatory_for_offline_pilot must be a boolean" in e
                            for e in validator.validate_manifest(data)))

    def test_non_boolean_full_scope_fails_even_when_pilot_is_valid(self):
        data = valid_manifest()
        data["suites"][0]["mandatory_for_full_offline_suite"] = 1
        self.assertTrue(any("mandatory_for_full_offline_suite must be a boolean" in e
                            for e in validator.validate_manifest(data)))

    def test_missing_both_scope_fields_fails(self):
        data = valid_manifest()
        del data["suites"][0]["mandatory_for_offline_pilot"]
        self.assertTrue(any("must declare boolean mandatory scope" in e
                            for e in validator.validate_manifest(data)))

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

    def test_unknown_scope_rejected(self):
        with self.assertRaises(ValueError):
            validator.mandatory_suite_ids(valid_manifest(), "production")

    def test_complete_candidate_bound_evidence_passes_structurally(self):
        sha = "a" * 40
        self.assertEqual(validator.validate_evidence(valid_manifest(), valid_evidence(sha), sha), [])

    def test_evidence_pass_is_not_provenance_attestation(self):
        # The schema has no authenticated run/artifact attestation. A fabricated
        # but well-formed envelope passes this structural validator by design.
        sha = "a" * 40
        fabricated = valid_evidence(sha)
        self.assertEqual(validator.validate_evidence(valid_manifest(), fabricated, sha), [])

    def test_stale_candidate_sha_fails(self):
        sha = "a" * 40
        evidence = valid_evidence(sha)
        evidence["candidate_sha"] = "b" * 40
        self.assertTrue(validator.validate_evidence(valid_manifest(), evidence, sha))

    def test_missing_mandatory_record_fails(self):
        sha = "a" * 40
        self.assertTrue(validator.validate_evidence(
            valid_manifest(), {"candidate_sha": sha, "results": {}}, sha
        ))

    def test_skipped_suite_fails(self):
        sha = "a" * 40
        evidence = valid_evidence(sha)
        evidence["results"]["suite-a"]["status"] = "SKIPPED"
        self.assertTrue(validator.validate_evidence(valid_manifest(), evidence, sha))

    def test_known_nonmandatory_suite_record_is_rejected(self):
        sha = "a" * 40
        data = valid_manifest()
        data["suites"].append({
            "id": "optional-suite", "domain": "example",
            "source_workflow": "other.yml", "commands": ["pytest tests/optional.py"],
            "timeout_minutes": 5, "mandatory_for_offline_pilot": False,
            "status": "conditional", "scope": "optional", "evidence": "optional report",
        })
        evidence = valid_evidence(sha)
        evidence["results"]["optional-suite"] = {
            "status": "PASS", "candidate_sha": sha, "run_id": 123,
            "completed_at": "2026-12-04T12:00:00Z",
            "commands": [{"command": "pytest tests/optional.py", "status": "PASS", "exit_code": 0}],
        }
        errors = validator.validate_evidence(data, evidence, sha)
        self.assertTrue(any("inventory must exactly match mandatory" in error for error in errors))

    def test_unknown_suite_record_fails(self):
        sha = "a" * 40
        evidence = valid_evidence()
        evidence["results"]["unlisted"] = {"status": "PASS"}
        self.assertTrue(validator.validate_evidence(valid_manifest(), evidence, "a" * 40))

    def test_missing_run_id_fails(self):
        sha = "a" * 40
        evidence = valid_evidence()
        del evidence["results"]["suite-a"]["run_id"]
        self.assertTrue(validator.validate_evidence(valid_manifest(), evidence, "a" * 40))

    def test_boolean_run_id_is_rejected(self):
        evidence = valid_evidence()
        evidence["results"]["suite-a"]["run_id"] = True
        self.assertTrue(validator.validate_evidence(valid_manifest(), evidence, "a" * 40))

    def test_missing_completion_time_fails(self):
        evidence = valid_evidence()
        del evidence["results"]["suite-a"]["completed_at"]
        self.assertTrue(validator.validate_evidence(valid_manifest(), evidence, "a" * 40))

    def test_malformed_completion_timestamp_fails(self):
        evidence = valid_evidence()
        evidence["results"]["suite-a"]["completed_at"] = "yesterday"
        errors = validator.validate_evidence(valid_manifest(), evidence, "a" * 40)
        self.assertTrue(any("completed_at must be ISO 8601" in e for e in errors))

    def test_timezone_naive_completion_timestamp_fails(self):
        evidence = valid_evidence()
        evidence["results"]["suite-a"]["completed_at"] = "2026-12-04T12:00:00"
        errors = validator.validate_evidence(valid_manifest(), evidence, "a" * 40)
        self.assertTrue(any("completed_at must include timezone" in e for e in errors))

    def test_invalid_expected_sha_fails(self):
        self.assertTrue(validator.validate_evidence(valid_manifest(), valid_evidence(), "not-a-sha"))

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
