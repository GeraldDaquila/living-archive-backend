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
    payload = artifact.read_bytes() if artifact else b"{}"
    name = artifact.name if artifact else "report.json"
    return [{"verificationResult": {
        "signature": {"certificate": {"sourceRepository": "GeraldDaquila/living-archive-backend"}},
        "verifiedTimestamps": [{"timestamp": "2026-12-04T12:00:00Z"}],
        "statement": {"subject": [{"name": name, "digest": {"sha256": hashlib.sha256(payload).hexdigest()}}],
                      "predicateType": "https://slsa.dev/provenance/v1"},
    }}]



class CandidateAttestationVerifierTests(unittest.TestCase):
    def test_inventory_includes_bundled_manifest_subject(self):
        self.assertEqual(
            REPORT_NAMES,
            ("report.json", "report.md", "full-suite-report.json", "manifest.v1.json"),
        )

    def test_directory_verification_checks_all_four_attested_subjects(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            write_reports(root, detailed=valid_detailed())
            verified = {"verified": True, "artifact": "fixture"}
            with patch(
                "scripts.verify_use_offline_candidate_attestations.verify_artifact",
                return_value=verified,
            ) as verifier:
                result = verify_report_directory(root)
            self.assertTrue(result["all_artifacts_verified"])
            self.assertEqual(verifier.call_count, 4)
            self.assertEqual(
                [call.args[0].name for call in verifier.call_args_list],
                list(REPORT_NAMES),
            )

    def test_provenance_only_verification_does_not_claim_evidence_validated(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            write_reports(root, detailed=valid_detailed())
            with patch(
                "scripts.verify_use_offline_candidate_attestations.verify_artifact",
                return_value={"verified": True, "artifact": "fixture"},
            ):
                result = verify_report_directory(root)
            self.assertTrue(result["all_artifacts_verified"])
            self.assertFalse(result["detailed_evidence_validated"])
            self.assertIsNone(result["evidence_validation"])
            self.assertEqual(
                result["status"],
                "GITHUB_ARTIFACT_PROVENANCE_VERIFIED_EVIDENCE_VALIDATION_REQUIRED",
            )

    def test_workflow_inline_attestation_gate_rejects_boolean_suite_count(self):
        workflow = Path(".github/workflows/use-offline-candidate-gate.yml").read_text(encoding="utf-8")
        self.assertIn("isinstance(suite_count, int) and not isinstance(suite_count, bool)", workflow)

    def test_boolean_suite_count_is_rejected_even_when_true_equals_one(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            write_reports(root, detailed=valid_detailed())
            detailed = valid_detailed()
            detailed["suite_count"] = True
            (root / "full-suite-report.json").write_text(json.dumps(detailed), encoding="utf-8")
            result = validate_report_directory(
                root, manifest_path=root / "manifest.v1.json", expected_sha=SHA,
                expected_run_id=RUN_ID, expected_job_outcome="success",
            )
            self.assertFalse(result["valid"])
            self.assertTrue(any("suite_count must be an integer" in error for error in result["errors"]))

    def test_known_nonmandatory_suite_cannot_be_added_to_attested_results(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            extra = {"id": "optional-suite", "domain": "example", "source_workflow": "other.yml",
                     "commands": ["python -m pytest tests/optional.py"], "timeout_minutes": 5,
                     "mandatory_for_full_offline_suite": False, "status": "runtime result",
                     "scope": "optional", "evidence": "optional report"}
            source_manifest = manifest()
            source_manifest["suites"].append(extra)
            manifest_path = root / "manifest.json"
            manifest_path.write_text(json.dumps(source_manifest), encoding="utf-8")
            write_reports(root, detailed=valid_detailed())
            (root / "manifest.v1.json").write_text(json.dumps(source_manifest), encoding="utf-8")
            detailed = valid_detailed()
            detailed["results"]["optional-suite"] = {
                "status": "PASS", "candidate_sha": SHA, "run_id": RUN_ID,
                "completed_at": "2026-12-04T12:00:00Z",
                "commands": [{"command": "python -m pytest tests/optional.py", "exit_code": 0, "status": "PASS"}],
            }
            (root / "full-suite-report.json").write_text(json.dumps(detailed), encoding="utf-8")
            result = validate_report_directory(
                root, manifest_path=manifest_path, expected_sha=SHA,
                expected_run_id=RUN_ID, expected_job_outcome="success",
            )
            self.assertFalse(result["valid"])
            self.assertTrue(any("inventory must exactly match mandatory" in error for error in result["errors"]))

    def test_missing_manifest_attestation_subject_fails_closed(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            write_reports(root, detailed=valid_detailed())
            outcomes = {
                name: {"verified": True, "artifact": name}
                for name in REPORT_NAMES
            }
            outcomes["manifest.v1.json"] = {
                "verified": False, "artifact": "manifest.v1.json",
                "reason": "artifact_missing",
            }
            with patch(
                "scripts.verify_use_offline_candidate_attestations.verify_artifact",
                side_effect=lambda path, gh="gh": outcomes[path.name],
            ):
                result = verify_report_directory(root)
            self.assertFalse(result["all_artifacts_verified"])
            self.assertFalse(result["status"].startswith(
                "GITHUB_ARTIFACT_PROVENANCE_AND_EVIDENCE_VALIDATED"
            ))
