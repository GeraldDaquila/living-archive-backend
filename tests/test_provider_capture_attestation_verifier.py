import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.verify_provider_capture_attestations import (
    REQUIRED_ARTIFACTS,
    SIGNER_WORKFLOW,
    verify_artifact,
    verify_capture_directory,
)


GH_VERSION_OK = subprocess.CompletedProcess(args=["gh", "version"], returncode=0, stdout="gh version 2.102.0 (2026-12-01)\\n", stderr="")


class ProviderCaptureAttestationVerifierTests(unittest.TestCase):

    def test_vulnerable_cli_version_fails_closed_before_attestation(self):
        old = subprocess.CompletedProcess(args=["gh", "version"], returncode=0, stdout="gh version 2.101.0\\n", stderr="")
        with patch("scripts.verify_provider_capture_attestations.subprocess.run", return_value=old) as run:
            result = verify_artifact(Path("/tmp/nonexistent-capture-artifact.json"))
        self.assertFalse(result["verified"])
        self.assertIn("gh_version_unsupported", result["reason"])
        run.assert_called_once_with(["gh", "version"], check=False, capture_output=True, text=True, timeout=20)

    def test_unparseable_cli_version_fails_closed(self):
        malformed = subprocess.CompletedProcess(args=["gh", "version"], returncode=0, stdout="GitHub CLI unknown\\n", stderr="")
        with patch("scripts.verify_provider_capture_attestations.subprocess.run", return_value=malformed):
            result = verify_artifact(Path("/tmp/nonexistent-capture-artifact.json"))
        self.assertFalse(result["verified"])
        self.assertEqual(result["reason"], "gh_version_output_unrecognized")

    def test_missing_artifact_fails_closed(self):
        result = verify_artifact(Path("/tmp/nonexistent-capture-artifact.json"))
        self.assertFalse(result["verified"])
        self.assertEqual(result["reason"], "artifact_missing")

    def test_attestation_command_pins_repo_and_signer_workflow(self):
        with tempfile.TemporaryDirectory() as tmp:
            artifact = Path(tmp) / "evidence.json"
            artifact.write_text("{}", encoding="utf-8")
            completed = subprocess.CompletedProcess(
                args=["gh"], returncode=0, stdout=json.dumps([{
                    "verificationResult": {
                        "signature": {"certificate": {"identity": "signed"}},
                        "statement": {"subject": [{"digest": {"sha256": hashlib.sha256(b"{}").hexdigest()}}]},
                    }
                }]), stderr=""
            )
            with patch("scripts.verify_provider_capture_attestations.subprocess.run", side_effect=lambda command, **kwargs: GH_VERSION_OK if command == ["gh", "version"] else completed) as run:
                result = verify_artifact(artifact)
            self.assertTrue(result["verified"])
            command = run.call_args.args[0]
            self.assertIn("--repo", command)
            self.assertIn("GeraldDaquila/living-archive-backend", command)
            self.assertIn("--signer-workflow", command)
            self.assertIn(SIGNER_WORKFLOW, command)
            self.assertIn("--format", command)
            self.assertIn("json", command)


    def test_missing_certificate_at_documented_signature_path_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            artifact = Path(tmp) / "evidence.json"
            artifact.write_text("{}", encoding="utf-8")
            completed = subprocess.CompletedProcess(
                args=["gh"], returncode=0, stdout=json.dumps([{
                    "verificationResult": {
                        "certificate": {"identity": "signed"},
                        "statement": {"subject": [{"digest": {"sha256": hashlib.sha256(b"{}").hexdigest()}}]},
                    }
                }]), stderr=""
            )
            with patch("scripts.verify_provider_capture_attestations.subprocess.run", side_effect=lambda command, **kwargs: GH_VERSION_OK if command == ["gh", "version"] else completed):
                result = verify_artifact(artifact)
            self.assertFalse(result["verified"])


    def test_artifact_read_error_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            artifact = Path(tmp) / "evidence.json"
            artifact.write_text("{}", encoding="utf-8")
            completed = subprocess.CompletedProcess(
                args=["gh"], returncode=0, stdout=json.dumps([{
                    "verificationResult": {
                        "signature": {"certificate": {"identity": "signed"}},
                        "statement": {"subject": [{"digest": {"sha256": hashlib.sha256(b"{}").hexdigest()}}]},
                    }
                }]), stderr=""
            )
            with patch("scripts.verify_provider_capture_attestations.subprocess.run", side_effect=lambda command, **kwargs: GH_VERSION_OK if command == ["gh", "version"] else completed), patch.object(Path, "read_bytes", side_effect=OSError("read denied")):
                result = verify_artifact(artifact)
            self.assertFalse(result["verified"])
            self.assertEqual(result["reason"], "artifact_read_failed")

    def test_cli_verifies_private_snapshot_of_original_artifact_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            artifact = Path(tmp) / "evidence.json"
            artifact.write_text("{}", encoding="utf-8")
            completed = subprocess.CompletedProcess(
                args=["gh"], returncode=0, stdout=json.dumps([{
                    "verificationResult": {
                        "signature": {"certificate": {"identity": "signed"}},
                        "statement": {"subject": [{"digest": {"sha256": hashlib.sha256(b"{}").hexdigest()}}]},
                    }
                }]), stderr=""
            )

            def inspect_snapshot(command, **kwargs):
                if command == ["gh", "version"]:
                    return GH_VERSION_OK
                snapshot = Path(command[3])
                self.assertNotEqual(snapshot, artifact)
                self.assertEqual(snapshot.read_bytes(), b"{}")
                return completed

            with patch("scripts.verify_provider_capture_attestations.subprocess.run", side_effect=inspect_snapshot):
                result = verify_artifact(artifact)
            self.assertTrue(result["verified"])

    def test_artifact_replacement_during_verification_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            artifact = Path(tmp) / "evidence.json"
            artifact.write_text("{}", encoding="utf-8")
            completed = subprocess.CompletedProcess(
                args=["gh"], returncode=0, stdout=json.dumps([{
                    "verificationResult": {
                        "signature": {"certificate": {"identity": "signed"}},
                        "statement": {"subject": [{"digest": {"sha256": hashlib.sha256(b"{}").hexdigest()}}]},
                    }
                }]), stderr=""
            )

            def replace_artifact(command, **kwargs):
                if command == ["gh", "version"]:
                    return GH_VERSION_OK
                artifact.write_text('{"replaced":true}', encoding="utf-8")
                return completed

            with patch("scripts.verify_provider_capture_attestations.subprocess.run", side_effect=replace_artifact):
                result = verify_artifact(artifact)
            self.assertFalse(result["verified"])
            self.assertEqual(result["reason"], "artifact_changed_during_verification")

    def test_verifier_failure_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            artifact = Path(tmp) / "evidence.json"
            artifact.write_text("{}", encoding="utf-8")
            completed = subprocess.CompletedProcess(
                args=["gh"], returncode=1, stdout="", stderr="no matching attestation"
            )
            with patch("scripts.verify_provider_capture_attestations.subprocess.run", side_effect=lambda command, **kwargs: GH_VERSION_OK if command == ["gh", "version"] else completed):
                result = verify_artifact(artifact)
            self.assertFalse(result["verified"])
            self.assertEqual(result["reason"], "github_attestation_verification_failed")

    def test_directory_requires_all_four_signed_artifacts_and_withholds_semantic_claims(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            for name in REQUIRED_ARTIFACTS:
                (directory / name).write_text("{}", encoding="utf-8")
            completed = subprocess.CompletedProcess(
                args=["gh"], returncode=0, stdout=json.dumps([{
                    "verificationResult": {
                        "signature": {"certificate": {"identity": "signed"}},
                        "statement": {"subject": [{"digest": {"sha256": hashlib.sha256(b"{}").hexdigest()}}]},
                    }
                }]), stderr=""
            )
            with patch("scripts.verify_provider_capture_attestations.subprocess.run", side_effect=lambda command, **kwargs: GH_VERSION_OK if command == ["gh", "version"] else completed):
                result = verify_capture_directory(directory)
            self.assertTrue(result["all_artifacts_verified"])
            self.assertEqual(result["status"], "GITHUB_ARTIFACT_PROVENANCE_VERIFIED_LIMITED_SCOPE")
            self.assertFalse(result["trusted_capture_provenance_verified"])
            self.assertFalse(result["provider_invocation_independently_authenticated"])
            self.assertFalse(result["semantic_quality_or_efficacy_certified"])
            self.assertFalse(result["review_authorized"])
            self.assertEqual(result["artifact_count"], 4)


    def test_nonempty_json_without_verification_result_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            artifact = Path(tmp) / "evidence.json"
            artifact.write_text("{}", encoding="utf-8")
            completed = subprocess.CompletedProcess(
                args=["gh"], returncode=0, stdout=json.dumps([{"unverified": True}]), stderr=""
            )
            with patch("scripts.verify_provider_capture_attestations.subprocess.run", side_effect=lambda command, **kwargs: GH_VERSION_OK if command == ["gh", "version"] else completed):
                result = verify_artifact(artifact)
            self.assertFalse(result["verified"])
            self.assertEqual(
                result["reason"],
                "attestation_result_missing_certificate_or_matching_subject_digest",
            )

    def test_attestation_result_with_wrong_subject_digest_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            artifact = Path(tmp) / "evidence.json"
            artifact.write_text("{}", encoding="utf-8")
            completed = subprocess.CompletedProcess(
                args=["gh"], returncode=0,
                stdout=json.dumps([{
                    "verificationResult": {
                        "signature": {"certificate": {"identity": "signed"}},
                        "statement": {"subject": [{"digest": {"sha256": "wrong-digest"}}]},
                    }
                }]), stderr=""
            )
            with patch("scripts.verify_provider_capture_attestations.subprocess.run", return_value=completed):
                result = verify_artifact(artifact)
            self.assertFalse(result["verified"])

    def test_missing_one_of_four_artifacts_fails_directory_verification(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            for name in REQUIRED_ARTIFACTS[:-1]:
                (directory / name).write_text("{}", encoding="utf-8")
            result = verify_capture_directory(directory)
            self.assertFalse(result["all_artifacts_verified"])
            self.assertEqual(result["status"], "GITHUB_ARTIFACT_PROVENANCE_REJECTED")


if __name__ == "__main__":
    unittest.main()
