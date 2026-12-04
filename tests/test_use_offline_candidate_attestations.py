import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.verify_use_offline_candidate_attestations import (
    REPORT_NAMES,
    SIGNER_WORKFLOW,
    verify_artifact,
    verify_report_directory,
)


def valid_verified_statement():
    return [{"verificationResult": {
        "signature": {"certificate": {"sourceRepository": "GeraldDaquila/living-archive-backend"}},
        "verifiedTimestamps": [{"timestamp": "2026-12-04T12:00:00Z"}],
        "statement": {"subject": [{"name": "report.json"}], "predicateType": "https://slsa.dev/provenance/v1"}
    }}]


class UseOfflineCandidateAttestationTests(unittest.TestCase):
    def test_missing_artifact_fails_closed(self):
        result = verify_artifact(Path("/tmp/nonexistent-use-report.json"))
        self.assertFalse(result["verified"])
        self.assertEqual(result["reason"], "artifact_missing")

    def test_verification_pins_repository_and_signer_workflow(self):
        with tempfile.TemporaryDirectory() as tmp:
            artifact = Path(tmp) / "report.json"
            artifact.write_text("{}", encoding="utf-8")
            completed = subprocess.CompletedProcess(
                args=["gh"], returncode=0,
                stdout=json.dumps(valid_verified_statement()), stderr=""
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
            self.assertIn("--format", command)
            self.assertIn("json", command)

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

    def test_invalid_json_and_empty_attestation_results_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            artifact = Path(tmp) / "report.json"
            artifact.write_text("{}", encoding="utf-8")
            for stdout, reason in (("not-json", "attestation_verifier_output_invalid_json"),
                                   ("[]", "attestation_verifier_returned_no_verified_statement")):
                completed = subprocess.CompletedProcess(
                    args=["gh"], returncode=0, stdout=stdout, stderr=""
                )
                with patch("scripts.verify_use_offline_candidate_attestations.subprocess.run",
                           return_value=completed):
                    result = verify_artifact(artifact)
                self.assertFalse(result["verified"])
                self.assertEqual(result["reason"], reason)

    def test_both_artifacts_must_verify_and_claims_remain_limited(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            for name in REPORT_NAMES:
                (directory / name).write_text("{}", encoding="utf-8")
            completed = subprocess.CompletedProcess(
                args=["gh"], returncode=0, stdout=json.dumps(valid_verified_statement()), stderr=""
            )
            with patch("scripts.verify_use_offline_candidate_attestations.subprocess.run",
                       return_value=completed):
                result = verify_report_directory(directory)
            self.assertTrue(result["all_artifacts_verified"])
            self.assertEqual(result["status"], "GITHUB_ARTIFACT_PROVENANCE_VERIFIED_LIMITED_SCOPE")
            self.assertFalse(result["workflow_execution_semantics_independently_audited"])
            self.assertFalse(result["suite_command_execution_independently_proven"])
            self.assertFalse(result["candidate_release_readiness_certified"])
            self.assertEqual(result["artifact_count"], 2)

    def test_missing_markdown_report_fails_directory_verification(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory / REPORT_NAMES[0]).write_text("{}", encoding="utf-8")
            result = verify_report_directory(directory)
            self.assertFalse(result["all_artifacts_verified"])
            self.assertEqual(result["status"], "GITHUB_ARTIFACT_PROVENANCE_REJECTED")

    def test_nonempty_json_without_verification_result_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            artifact = Path(tmp) / "report.json"
            artifact.write_text("{}", encoding="utf-8")
            completed = subprocess.CompletedProcess(
                args=["gh"], returncode=0,
                stdout=json.dumps([{"attestation": {}}]), stderr=""
            )
            with patch("scripts.verify_use_offline_candidate_attestations.subprocess.run",
                       return_value=completed):
                result = verify_artifact(artifact)
            self.assertFalse(result["verified"])
            self.assertEqual(result["reason"], "attestation_verifier_returned_no_verified_statement")

    def test_verification_result_missing_statement_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            artifact = Path(tmp) / "report.json"
            artifact.write_text("{}", encoding="utf-8")
            completed = subprocess.CompletedProcess(
                args=["gh"], returncode=0,
                stdout=json.dumps([{"verificationResult": {"signature": {"certificate": {}}}}]), stderr=""
            )
            with patch("scripts.verify_use_offline_candidate_attestations.subprocess.run",
                       return_value=completed):
                result = verify_artifact(artifact)
            self.assertFalse(result["verified"])
            self.assertEqual(result["reason"], "attestation_verifier_returned_no_verified_statement")

    def test_verification_result_requires_certificate_and_timestamp_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            artifact = Path(tmp) / "report.json"
            artifact.write_text("{}", encoding="utf-8")
            completed = subprocess.CompletedProcess(
                args=["gh"], returncode=0,
                stdout=json.dumps([{"verificationResult": {
                    "signature": {"certificate": {"sourceRepository": "GeraldDaquila/living-archive-backend"}},
                    "verifiedTimestamps": [{"timestamp": "2026-12-04T12:00:00Z"}],
                    "statement": {"subject": [{"name": "report.json"}], "predicateType": "https://slsa.dev/provenance/v1"}
                }}]), stderr=""
            )
            with patch("scripts.verify_use_offline_candidate_attestations.subprocess.run",
                       return_value=completed):
                result = verify_artifact(artifact)
            self.assertTrue(result["verified"])


if __name__ == "__main__":
    unittest.main()
