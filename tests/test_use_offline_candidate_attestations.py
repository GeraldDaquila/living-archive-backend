import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.verify_use_offline_candidate_attestations import (
    REPORT_NAMES, SIGNER_WORKFLOW, verify_artifact, verify_report_directory,
    validate_report_directory,
)


SHA = "a" * 40
RUN_ID = "12345"


def manifest():
    return {
        "schema_version": "1.0.0",
        "rules": {"fail_closed": "missing/skip/failure blocks green"},
        "suites": [{
            "id": "suite-a", "domain": "example", "source_workflow": "example.yml",
            "commands": ["python -m unittest"], "timeout_minutes": 5,
            "mandatory_for_full_offline_suite": True, "status": "runtime result",
            "scope": "local-only", "evidence": "candidate report",
        }],
    }


def valid_summary(outcome="success"):
    return {
        "candidate_sha": SHA, "run_id": RUN_ID, "job_outcome": outcome,
        "scope": "offline repository-local candidate QA",
        "live_services_touched": False, "release_readiness": "not established",
    }


def valid_detailed(outcome="PASS"):
    return {
        "schema_version": "1.0.0", "candidate_sha": SHA,
        "scope": "manifest mandatory full-offline suites only",
        "overall_status": outcome, "release_readiness": "NOT_ESTABLISHED",
        "live_services_touched": False, "suite_count": 1,
        "results": {"suite-a": {
            "status": outcome, "candidate_sha": SHA, "run_id": RUN_ID,
            "completed_at": "2026-12-04T12:00:00+00:00",
            "commands": [{"command": "python -m unittest",
                          "exit_code": 0 if outcome == "PASS" else 1,
                          "status": outcome}],
        }},
    }


def write_reports(directory, *, summary=None, detailed=None):
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "report.json").write_text(
        json.dumps(summary if summary is not None else valid_summary()), encoding="utf-8"
    )
    (directory / "report.md").write_text("# summary\n", encoding="utf-8")
    (directory / "manifest.v1.json").write_text(json.dumps(manifest()), encoding="utf-8")
    if detailed is not None:
        (directory / "full-suite-report.json").write_text(
            json.dumps(detailed), encoding="utf-8"
        )


def valid_verified_statement(artifact=None):
    return [{"verificationResult": {
        "signature": {"certificate": {"sourceRepository": "GeraldDaquila/living-archive-backend"}},
        "verifiedTimestamps": [{"timestamp": "2026-12-04T12:00:00Z"}],
        "statement": {"subject": [{"name": artifact.name if artifact else "report.json", "digest": {"sha256": hashlib.sha256(artifact.read_bytes() if artifact else b\"{}\").hexdigest()}}],
                      "predicateType": "https://slsa.dev/provenance/v1"},
    }}]


class UseOfflineCandidateAttestationTests(unittest.TestCase):
    def test_verifier_supports_package_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            artifact = Path(tmp) / "report.json"
            artifact.write_text("{}", encoding="utf-8")
            completed = subprocess.CompletedProcess(
                args=["gh"], returncode=0, stdout=json.dumps(valid_verified_statement(artifact)), stderr=""
            )
            with patch("scripts.verify_use_offline_candidate_attestations.subprocess.run",
                       return_value=completed):
                result = verify_artifact(artifact)
            self.assertTrue(result["verified"])

    def test_missing_artifact_fails_closed(self):
        result = verify_artifact(Path("/tmp/nonexistent-use-report.json"))
        self.assertFalse(result["verified"])
        self.assertEqual(result["reason"], "artifact_missing")

    def test_verification_pins_repository_and_signer_workflow(self):
        with tempfile.TemporaryDirectory() as tmp:
            artifact = Path(tmp) / "report.json"
            artifact.write_text("{}", encoding="utf-8")
            completed = subprocess.CompletedProcess(
                args=["gh"], returncode=0, stdout=json.dumps(valid_verified_statement()), stderr=""
            )
            with patch("scripts.verify_use_offline_candidate_attestations.subprocess.run",
                       return_value=completed) as run:
                result = verify_artifact(artifact)
            self.assertTrue(result["verified"])
            command = run.call_args.args[0]
            self.assertIn("--repo", command)
            self.assertIn("GeraldDaquila/living-archive-backend", command)
            self.assertIn("--signer-workflow", command)
            self.assertIn(SIGNER_WORKFLOW, command)

    def test_detailed_report_is_a_required_attested_subject(self):
        self.assertEqual(REPORT_NAMES, ("report.json", "report.md", "full-suite-report.json"))
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            write_reports(directory, detailed=valid_detailed())
            def verified_for_command(command, **kwargs):
                artifact = Path(command[3])
                return subprocess.CompletedProcess(args=command, returncode=0,
                    stdout=json.dumps(valid_verified_statement(artifact)), stderr="")
            with patch("scripts.verify_use_offline_candidate_attestations.subprocess.run",
                       side_effect=verified_for_command) as run:
                result = verify_report_directory(directory)
            self.assertTrue(result["all_artifacts_verified"])
            self.assertEqual(run.call_count, 3)

    def test_missing_detailed_report_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            write_reports(directory)
            completed = subprocess.CompletedProcess(
                args=["gh"], returncode=0, stdout=json.dumps(valid_verified_statement()), stderr=""
            )
            with patch("scripts.verify_use_offline_candidate_attestations.subprocess.run",
                       return_value=completed):
                result = verify_report_directory(directory)
            self.assertFalse(result["all_artifacts_verified"])
            self.assertEqual(result["status"], "GITHUB_ARTIFACT_PROVENANCE_REJECTED")

    def test_valid_detailed_report_binds_sha_run_and_manifest_inventory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            reports = root / "reports"
            write_reports(reports, detailed=valid_detailed())
            (reports / "manifest.v1.json").unlink()
            manifest_path = root / "manifest.json"
            manifest_path.write_text(json.dumps(manifest()), encoding="utf-8")
            result = validate_report_directory(
                reports, manifest_path=manifest_path, expected_sha=SHA,
                expected_run_id=RUN_ID, expected_job_outcome="success",
            )
            self.assertTrue(result["valid"], result["errors"])
            self.assertEqual(result["mandatory_suite_count"], 1)

    def test_failed_upstream_outcome_rejected_even_when_summary_matches(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            reports = root / "reports"
            write_reports(reports, summary=valid_summary("failure"), detailed=valid_detailed())
            manifest_path = root / "manifest.json"
            manifest_path.write_text(json.dumps(manifest()), encoding="utf-8")
            result = validate_report_directory(
                reports, manifest_path=manifest_path, expected_sha=SHA,
                expected_run_id=RUN_ID, expected_job_outcome="failure",
            )
            self.assertFalse(result["valid"])
            self.assertTrue(any("outcome must be success" in error for error in result["errors"]))

    def test_missing_attested_manifest_copy_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            reports = root / "reports"
            write_reports(reports, detailed=valid_detailed())
            manifest_path = root / "manifest.json"
            manifest_path.write_text(json.dumps(manifest()), encoding="utf-8")
            result = validate_report_directory(
                reports, manifest_path=manifest_path, expected_sha=SHA,
                expected_run_id=RUN_ID, expected_job_outcome="success",
            )
            self.assertFalse(result["valid"])
            self.assertTrue(any("bundled attested manifest is missing" in error for error in result["errors"]))

    def test_attested_manifest_copy_must_match_validated_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            reports = root / "reports"
            write_reports(reports, detailed=valid_detailed())
            (reports / "manifest.v1.json").write_text(json.dumps({"suites": []}), encoding="utf-8")
            manifest_path = root / "manifest.json"
            manifest_path.write_text(json.dumps(manifest()), encoding="utf-8")
            result = validate_report_directory(
                reports, manifest_path=manifest_path, expected_sha=SHA,
                expected_run_id=RUN_ID, expected_job_outcome="success",
            )
            self.assertFalse(result["valid"])
            self.assertTrue(any("bundled attested manifest" in error for error in result["errors"]))

    def test_wrong_sha_run_id_and_job_outcome_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            reports = root / "reports"
            write_reports(reports, detailed=valid_detailed())
            manifest_path = root / "manifest.json"
            manifest_path.write_text(json.dumps(manifest()), encoding="utf-8")
            cases = (("b" * 40, RUN_ID, "success"), (SHA, "999", "success"),
                     (SHA, RUN_ID, "failure"))
            for expected_sha, expected_run, outcome in cases:
                result = validate_report_directory(
                    reports, manifest_path=manifest_path, expected_sha=expected_sha,
                    expected_run_id=expected_run, expected_job_outcome=outcome,
                )
                self.assertFalse(result["valid"])

    def test_missing_skipped_or_failed_mandatory_suite_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            reports = root / "reports"
            manifest_path = root / "manifest.json"
            manifest_path.write_text(json.dumps(manifest()), encoding="utf-8")
            for status in ("SKIPPED", "FAIL", "PENDING"):
                detailed = valid_detailed(status)
                write_reports(reports, detailed=detailed)
                result = validate_report_directory(
                    reports, manifest_path=manifest_path, expected_sha=SHA,
                    expected_run_id=RUN_ID, expected_job_outcome="success",
                )
                self.assertFalse(result["valid"])
            detailed = valid_detailed()
            detailed["results"] = {}
            write_reports(reports, detailed=detailed)
            result = validate_report_directory(
                reports, manifest_path=manifest_path, expected_sha=SHA,
                expected_run_id=RUN_ID, expected_job_outcome="success",
            )
            self.assertFalse(result["valid"])

    def test_failed_or_missing_command_evidence_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            reports = root / "reports"
            manifest_path = root / "manifest.json"
            manifest_path.write_text(json.dumps(manifest()), encoding="utf-8")
            detailed = valid_detailed()
            detailed["results"]["suite-a"]["commands"][0]["exit_code"] = 2
            write_reports(reports, detailed=detailed)
            result = validate_report_directory(
                reports, manifest_path=manifest_path, expected_sha=SHA,
                expected_run_id=RUN_ID, expected_job_outcome="success",
            )
            self.assertFalse(result["valid"])
            detailed["results"]["suite-a"]["commands"] = []
            write_reports(reports, detailed=detailed)
            result = validate_report_directory(
                reports, manifest_path=manifest_path, expected_sha=SHA,
                expected_run_id=RUN_ID, expected_job_outcome="success",
            )
            self.assertFalse(result["valid"])

    def test_scope_and_readiness_boundary_are_required(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            reports = root / "reports"
            manifest_path = root / "manifest.json"
            manifest_path.write_text(json.dumps(manifest()), encoding="utf-8")
            detailed = valid_detailed()
            detailed["live_services_touched"] = True
            write_reports(reports, detailed=detailed)
            result = validate_report_directory(
                reports, manifest_path=manifest_path, expected_sha=SHA,
                expected_run_id=RUN_ID, expected_job_outcome="success",
            )
            self.assertFalse(result["valid"])

    def test_verifier_rejects_subject_without_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            artifact = Path(tmp) / "report.json"
            artifact.write_text("{}", encoding="utf-8")
            statement = valid_verified_statement()
            statement[0]["verificationResult"]["statement"]["subject"] = [{"name": "report.json"}]
            completed = subprocess.CompletedProcess(
                args=["gh"], returncode=0, stdout=json.dumps(statement), stderr=""
            )
            with patch("scripts.verify_use_offline_candidate_attestations.subprocess.run",
                       return_value=completed):
                result = verify_artifact(artifact)
            self.assertFalse(result["verified"])
            self.assertEqual(result["reason"], "attestation_subject_mismatch")

    def test_verifier_rejects_malformed_sha256_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            artifact = Path(tmp) / "report.json"
            artifact.write_text("{}", encoding="utf-8")
            for digest in ("b" * 63, "g" * 64, ""):
                statement = valid_verified_statement()
                statement[0]["verificationResult"]["statement"]["subject"][0]["digest"]["sha256"] = digest
                completed = subprocess.CompletedProcess(
                    args=["gh"], returncode=0, stdout=json.dumps(statement), stderr=""
                )
                with patch("scripts.verify_use_offline_candidate_attestations.subprocess.run",
                           return_value=completed):
                    result = verify_artifact(artifact)
                self.assertFalse(result["verified"])
                self.assertEqual(result["reason"], "attestation_subject_digest_mismatch")

    def test_verifier_rejects_well_formed_but_wrong_sha256_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            artifact = Path(tmp) / "report.json"
            artifact.write_text("{}", encoding="utf-8")
            statement = valid_verified_statement()
            statement[0]["verificationResult"]["statement"]["subject"][0]["digest"]["sha256"] = "b" * 64
            completed = subprocess.CompletedProcess(
                args=["gh"], returncode=0, stdout=json.dumps(statement), stderr=""
            )
            with patch("scripts.verify_use_offline_candidate_attestations.subprocess.run",
                       return_value=completed):
                result = verify_artifact(artifact)
            self.assertFalse(result["verified"])
            self.assertEqual(result["reason"], "attestation_subject_digest_mismatch")

    def test_verifier_rejects_attestation_for_wrong_subject(self):
        with tempfile.TemporaryDirectory() as tmp:
            artifact = Path(tmp) / "report.json"
            artifact.write_text("{}", encoding="utf-8")
            statement = valid_verified_statement()
            statement[0]["verificationResult"]["statement"]["subject"] = [{"name": "other.json"}]
            completed = subprocess.CompletedProcess(
                args=["gh"], returncode=0, stdout=json.dumps(statement), stderr=""
            )
            with patch("scripts.verify_use_offline_candidate_attestations.subprocess.run",
                       return_value=completed):
                result = verify_artifact(artifact)
            self.assertFalse(result["verified"])
            self.assertEqual(result["reason"], "attestation_subject_mismatch")

    def test_nonzero_verifier_exit_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            artifact = Path(tmp) / "report.json"
            artifact.write_text("{}", encoding="utf-8")
            completed = subprocess.CompletedProcess(
                args=["gh"], returncode=1, stdout="", stderr="no matching attestation"
            )
            with patch("scripts.verify_use_offline_candidate_attestations.subprocess.run",
                       return_value=completed):
                result = verify_artifact(artifact)
            self.assertFalse(result["verified"])
            self.assertEqual(result["reason"], "github_attestation_verification_failed")

    def test_invalid_json_and_empty_verification_output_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            artifact = Path(tmp) / "report.json"
            artifact.write_text("{}", encoding="utf-8")
            for stdout, reason in (
                ("not-json", "attestation_verifier_output_invalid_json"),
                ("[]", "attestation_verifier_returned_no_verified_statement"),
            ):
                completed = subprocess.CompletedProcess(
                    args=["gh"], returncode=0, stdout=stdout, stderr=""
                )
                with patch("scripts.verify_use_offline_candidate_attestations.subprocess.run",
                           return_value=completed):
                    result = verify_artifact(artifact)
                self.assertFalse(result["verified"])
                self.assertEqual(result["reason"], reason)


if __name__ == "__main__":
    unittest.main()
