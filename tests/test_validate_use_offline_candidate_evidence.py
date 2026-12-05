import json
import tempfile
import unittest
from pathlib import Path

from scripts.validate_use_offline_candidate_evidence import validate_report_directory

SHA = "a" * 40
RUN = "12345"


class CandidateEvidenceValidationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.reports = self.root / "reports"
        self.reports.mkdir()
        self.manifest_path = self.root / "manifest.json"
        self.manifest = {
            "schema_version": "1.0.0", "rules": {"fail_closed": True},
            "suites": [{
                "id": "suite-a", "domain": "test", "source_workflow": "test.yml",
                "commands": ["python -m unittest"], "timeout_minutes": 5,
                "mandatory_for_full_offline_suite": True, "status": "runtime",
                "scope": "offline", "evidence": "full report",
            }],
        }
        self.manifest_path.write_text(json.dumps(self.manifest), encoding="utf-8")
        (self.reports / "manifest.v1.json").write_text(json.dumps(self.manifest), encoding="utf-8")
        self.write_reports()

    def tearDown(self):
        self.tmp.cleanup()

    def summary(self):
        return {
            "candidate_sha": SHA, "run_id": RUN, "job_outcome": "success",
            "live_services_touched": False, "release_readiness": "not established",
        }

    def detailed(self):
        return {
            "schema_version": "1.0.0", "candidate_sha": SHA,
            "scope": "manifest mandatory full-offline suites only",
            "overall_status": "PASS", "release_readiness": "NOT_ESTABLISHED",
            "live_services_touched": False, "suite_count": 1,
            "results": {"suite-a": {
                "status": "PASS", "candidate_sha": SHA, "run_id": RUN,
                "completed_at": "2026-12-04T12:00:00Z",
                "commands": [{"command": "python -m unittest", "exit_code": 0, "status": "PASS"}],
            }},
        }

    def write_reports(self, summary=None, detailed=None):
        (self.reports / "report.json").write_text(
            json.dumps(summary if summary is not None else self.summary()), encoding="utf-8"
        )
        (self.reports / "report.md").write_text("# summary\n", encoding="utf-8")
        (self.reports / "full-suite-report.json").write_text(
            json.dumps(detailed if detailed is not None else self.detailed()), encoding="utf-8"
        )

    def validate(self):
        return validate_report_directory(
            self.reports, manifest_path=self.manifest_path, expected_sha=SHA,
            expected_run_id=RUN, expected_job_outcome="success",
        )


    def test_missing_bundled_attested_manifest_is_rejected(self):
        (self.reports / "manifest.v1.json").unlink()
        result = self.validate()
        self.assertFalse(result["valid"])
        self.assertTrue(any("bundled attested manifest is missing" in e for e in result["errors"]))

    def test_bundled_attested_manifest_mismatch_is_rejected(self):
        bundled = self.reports / "manifest.v1.json"
        altered = dict(self.manifest)
        altered["suites"] = []
        bundled.write_text(json.dumps(altered), encoding="utf-8")
        result = self.validate()
        self.assertFalse(result["valid"])
        self.assertTrue(any("bundled attested manifest" in e for e in result["errors"]))

    def test_valid_candidate_bound_mandatory_report_passes(self):
        result = self.validate()
        self.assertTrue(result["valid"], result["errors"])
        self.assertEqual(result["mandatory_suite_count"], 1)

    def test_wrong_candidate_sha_is_rejected(self):
        self.write_reports(detailed={**self.detailed(), "candidate_sha": "b" * 40})
        self.assertFalse(self.validate()["valid"])

    def test_wrong_run_id_is_rejected(self):
        detailed = self.detailed()
        detailed["results"]["suite-a"]["run_id"] = "999"
        self.write_reports(detailed=detailed)
        self.assertFalse(self.validate()["valid"])

    def test_non_pass_and_missing_mandatory_suite_are_rejected(self):
        for status in ("SKIPPED", "FAIL", "PENDING"):
            detailed = self.detailed()
            detailed["overall_status"] = "FAIL_CLOSED"
            detailed["results"]["suite-a"]["status"] = status
            self.write_reports(detailed=detailed)
            self.assertFalse(self.validate()["valid"])
        detailed = self.detailed()
        detailed["results"] = {}
        self.write_reports(detailed=detailed)
        self.assertFalse(self.validate()["valid"])

    def test_failed_or_missing_command_evidence_is_rejected(self):
        detailed = self.detailed()
        detailed["results"]["suite-a"]["commands"][0]["exit_code"] = 2
        self.write_reports(detailed=detailed)
        self.assertFalse(self.validate()["valid"])
        detailed["results"]["suite-a"]["commands"] = []
        self.write_reports(detailed=detailed)
        self.assertFalse(self.validate()["valid"])

    def test_known_nonmandatory_suite_cannot_be_added_to_attested_results(self):
        manifest = dict(self.manifest)
        manifest["suites"] = list(manifest["suites"]) + [{
            "id": "optional-suite", "domain": "test", "source_workflow": "other.yml",
            "commands": ["python -m pytest tests/optional.py"], "timeout_minutes": 5,
            "mandatory_for_full_offline_suite": False, "status": "runtime",
            "scope": "optional", "evidence": "optional evidence",
        }]
        self.manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        (self.reports / "manifest.v1.json").write_text(json.dumps(manifest), encoding="utf-8")
        detailed = self.detailed()
        detailed["results"]["optional-suite"] = {
            "status": "PASS", "candidate_sha": SHA, "run_id": RUN,
            "completed_at": "2026-12-04T12:00:00Z",
            "commands": [{"command": "python -m pytest tests/optional.py", "exit_code": 0, "status": "PASS"}],
        }
        self.write_reports(detailed=detailed)
        result = self.validate()
        self.assertFalse(result["valid"])
        self.assertTrue(any("inventory must exactly match mandatory" in error for error in result["errors"]))

    def test_missing_timestamp_and_scope_boundary_are_rejected(self):
        detailed = self.detailed()
        del detailed["results"]["suite-a"]["completed_at"]
        self.write_reports(detailed=detailed)
        self.assertFalse(self.validate()["valid"])
        detailed = self.detailed()
        detailed["release_readiness"] = "READY"
        self.write_reports(detailed=detailed)
        self.assertFalse(self.validate()["valid"])
        detailed = self.detailed()
        detailed["live_services_touched"] = True
        self.write_reports(detailed=detailed)
        self.assertFalse(self.validate()["valid"])


    def test_failed_upstream_job_cannot_validate_even_with_matching_summary(self):
        summary = self.summary()
        summary["job_outcome"] = "failure"
        self.write_reports(summary=summary)
        result = validate_report_directory(
            self.reports, manifest_path=self.manifest_path, expected_sha=SHA,
            expected_run_id=RUN, expected_job_outcome="failure",
        )
        self.assertFalse(result["valid"])
        self.assertTrue(any("job outcome must be success" in e for e in result["errors"]))

    def test_summary_identity_and_job_outcome_are_bound(self):
        for key, value in (
            ("candidate_sha", "b" * 40), ("run_id", "999"), ("job_outcome", "failure"),
        ):
            summary = self.summary()
            summary[key] = value
            self.write_reports(summary=summary)
            self.assertFalse(self.validate()["valid"])


    def test_command_evidence_must_match_manifest_exactly(self):
        detailed = self.detailed()
        detailed["results"]["suite-a"]["commands"][0]["command"] = "python -c 'print(1)' "
        self.write_reports(detailed=detailed)
        result = self.validate()
        self.assertFalse(result["valid"])
        self.assertTrue(any("does not match manifest command" in error for error in result["errors"]))

    def test_extra_command_evidence_is_rejected(self):
        detailed = self.detailed()
        detailed["results"]["suite-a"]["commands"].append({
            "command": "unlisted command", "exit_code": 0, "status": "PASS",
        })
        self.write_reports(detailed=detailed)
        result = self.validate()
        self.assertFalse(result["valid"])
        self.assertTrue(any("count does not match manifest" in error for error in result["errors"]))

    def test_boolean_suite_count_is_rejected_as_not_integer(self):
        detailed = self.detailed()
        detailed["suite_count"] = True
        self.write_reports(detailed=detailed)
        result = self.validate()
        self.assertFalse(result["valid"])
        self.assertTrue(any("suite_count must be an integer" in error for error in result["errors"]))

    def test_boolean_exit_code_is_rejected_as_not_integer_zero(self):
        detailed = self.detailed()
        detailed["results"]["suite-a"]["commands"][0]["exit_code"] = False
        self.write_reports(detailed=detailed)
        self.assertFalse(self.validate()["valid"])


if __name__ == "__main__":
    unittest.main()
