#!/usr/bin/env python3
"""Verify GitHub provenance and validate the complete USE candidate evidence set.

Cryptographic verification authenticates artifact bytes and signer identity.
Structural validation binds the detailed suite report to this run, candidate
SHA and source-controlled mandatory suite inventory. Neither proves that test
assertions are semantically correct or establishes release readiness.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Sequence

try:
    from validate_use_offline_suite_manifest import (
        mandatory_suite_ids, validate_evidence, validate_manifest,
    )
except ImportError:
    from scripts.validate_use_offline_suite_manifest import (
        mandatory_suite_ids, validate_evidence, validate_manifest,
    )

REPOSITORY = "GeraldDaquila/living-archive-backend"
SIGNER_WORKFLOW = (
    "GeraldDaquila/living-archive-backend/"
    ".github/workflows/use-offline-candidate-gate.yml"
)
REPORT_NAMES = ("report.json", "report.md", "full-suite-report.json", "manifest.v1.json")


def verify_artifact(path: Path, *, gh: str = "gh") -> dict:
    if not path.is_file():
        return {"artifact": str(path), "verified": False, "reason": "artifact_missing"}
    command = [
        gh, "attestation", "verify", str(path), "--repo", REPOSITORY,
        "--signer-workflow", SIGNER_WORKFLOW, "--format", "json",
    ]
    try:
        completed = subprocess.run(
            command, check=False, capture_output=True, text=True, timeout=120
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"artifact": str(path), "verified": False,
                "reason": "attestation_verifier_unavailable", "detail": str(exc)}
    if completed.returncode != 0:
        return {"artifact": str(path), "verified": False,
                "reason": "github_attestation_verification_failed",
                "detail": completed.stderr.strip() or completed.stdout.strip()}
    try:
        verified = json.loads(completed.stdout)
    except json.JSONDecodeError:
        return {"artifact": str(path), "verified": False,
                "reason": "attestation_verifier_output_invalid_json"}
    if not isinstance(verified, list) or not verified:
        return {"artifact": str(path), "verified": False,
                "reason": "attestation_verifier_returned_no_verified_statement"}
    for item in verified:
        if not isinstance(item, dict):
            return {"artifact": str(path), "verified": False,
                    "reason": "attestation_verifier_output_invalid_entry"}
        result = item.get("verificationResult")
        if not isinstance(result, dict):
            return {"artifact": str(path), "verified": False,
                    "reason": "attestation_verifier_returned_no_verified_statement"}
        signature = result.get("signature")
        certificate = signature.get("certificate") if isinstance(signature, dict) else None
        timestamps = result.get("verifiedTimestamps")
        statement = result.get("statement")
        if not isinstance(certificate, dict) or not certificate:
            return {"artifact": str(path), "verified": False,
                    "reason": "attestation_verification_certificate_missing"}
        if not isinstance(timestamps, list) or not timestamps:
            return {"artifact": str(path), "verified": False,
                    "reason": "attestation_verified_timestamp_missing"}
        if not isinstance(statement, dict) or not isinstance(statement.get("subject"), list) or not statement.get("subject") or not statement.get("predicateType"):
            return {"artifact": str(path), "verified": False,
                    "reason": "attestation_verified_statement_incomplete"}
        subjects = statement["subject"]
        matching_subjects = [
            subject for subject in subjects
            if isinstance(subject, dict)
            and subject.get("name") in {path.name, path.as_posix()}
        ]
        if not matching_subjects:
            return {"artifact": str(path), "verified": False,
                    "reason": "attestation_subject_mismatch"}
        try:
            actual_sha256 = hashlib.sha256(path.read_bytes()).hexdigest()
        except OSError as exc:
            return {"artifact": str(path), "verified": False,
                    "reason": "artifact_read_failed", "detail": str(exc)}
        if not any(
            isinstance(subject.get("digest"), dict)
            and isinstance(subject["digest"].get("sha256"), str)
            and re.fullmatch(r"[0-9a-fA-F]{64}", subject["digest"]["sha256"])
            and subject["digest"]["sha256"].lower() == actual_sha256
            for subject in matching_subjects
        ):
            return {"artifact": str(path), "verified": False,
                    "reason": "attestation_subject_digest_mismatch"}
    return {"artifact": str(path), "verified": True,
            "verified_attestation_count": len(verified), "repository": REPOSITORY,
            "signer_workflow": SIGNER_WORKFLOW,
            "verification_output_structure_checked": True}


def _read_json(path: Path, label: str) -> tuple[dict | None, list[str]]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return None, [f"{label}: cannot read valid JSON: {exc}"]
    if not isinstance(value, dict):
        return None, [f"{label}: root must be an object"]
    return value, []


def validate_report_directory(
    directory: Path, *, manifest_path: Path, expected_sha: str,
    expected_run_id: str, expected_job_outcome: str,
) -> dict:
    errors: list[str] = []
    if expected_job_outcome != "success":
        errors.append("offline QA job outcome must be success before evidence can validate")
    summary, issues = _read_json(directory / "report.json", "summary report")
    errors.extend(issues)
    detailed, issues = _read_json(directory / "full-suite-report.json", "full-suite report")
    errors.extend(issues)

    if summary is not None:
        if summary.get("candidate_sha") != expected_sha:
            errors.append("summary candidate SHA mismatch")
        if str(summary.get("run_id")) != str(expected_run_id):
            errors.append("summary run ID mismatch")
        if summary.get("job_outcome") != expected_job_outcome:
            errors.append("summary job outcome mismatch")
        if summary.get("live_services_touched") is not False:
            errors.append("summary must assert live_services_touched=false")
        if summary.get("release_readiness") != "not established":
            errors.append("summary release-readiness boundary mismatch")

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        manifest = None
        errors.append(f"manifest: cannot read valid JSON: {exc}")
    if manifest is not None:
        errors.extend(f"manifest: {issue}" for issue in validate_manifest(manifest))
        bundled_path = directory / "manifest.v1.json"
        if manifest_path.resolve() != bundled_path.resolve():
            if not bundled_path.is_file():
                errors.append("bundled attested manifest is missing")
            else:
                try:
                    bundled_manifest = json.loads(bundled_path.read_text(encoding="utf-8"))
                    if bundled_manifest != manifest:
                        errors.append("bundled attested manifest does not match validation manifest")
                except (OSError, json.JSONDecodeError) as exc:
                    errors.append(f"bundled attested manifest: cannot read valid JSON: {exc}")

    mandatory_ids = (
        mandatory_suite_ids(manifest, "full_offline_suite")
        if isinstance(manifest, dict) else set()
    )
    if detailed is not None and isinstance(manifest, dict):
        errors.extend(
            f"full-suite report: {issue}"
            for issue in validate_evidence(
                manifest, detailed, expected_sha, scope="full_offline_suite"
            )
        )
        if detailed.get("overall_status") != "PASS":
            errors.append("full-suite overall_status must be PASS")
        suite_count = detailed.get("suite_count")
        if isinstance(suite_count, bool) or not isinstance(suite_count, int) or suite_count != len(mandatory_ids):
            errors.append("full-suite suite_count must be an integer matching mandatory suite inventory")
        if detailed.get("release_readiness") != "NOT_ESTABLISHED":
            errors.append("full-suite release_readiness must be NOT_ESTABLISHED")
        if detailed.get("live_services_touched") is not False:
            errors.append("full-suite live_services_touched must be false")
        results = detailed.get("results")
        if not isinstance(results, dict):
            errors.append("full-suite results must be an object")
        else:
            if set(results) != mandatory_ids:
                errors.append("full-suite results inventory must exactly match mandatory suite inventory")
            for suite_id in sorted(mandatory_ids):
                record = results.get(suite_id)
                if not isinstance(record, dict):
                    continue
                if str(record.get("run_id")) != str(expected_run_id):
                    errors.append(f"{suite_id}: run ID mismatch")
                commands = record.get("commands")
                if not isinstance(commands, list) or not commands:
                    errors.append(f"{suite_id}: command evidence must be a non-empty list")
                elif any(
                    not isinstance(command, dict)
                    or command.get("status") != "PASS"
                    or command.get("exit_code") != 0
                    for command in commands
                ):
                    errors.append(f"{suite_id}: command outcomes must all be PASS with exit code 0")

    return {
        "valid": not errors,
        "errors": errors,
        "expected_candidate_sha": expected_sha,
        "expected_run_id": str(expected_run_id),
        "mandatory_suite_count": len(mandatory_ids),
        "semantic_limits": {
            "workflow_execution_semantics_independently_audited": False,
            "test_assertion_correctness_proven": False,
            "candidate_release_readiness_certified": False,
        },
    }


def verify_report_directory(
    directory: Path, *, gh: str = "gh", manifest_path: Path | None = None,
    expected_sha: str | None = None, expected_run_id: str | None = None,
    expected_job_outcome: str | None = None,
) -> dict:
    results = [verify_artifact(directory / name, gh=gh) for name in REPORT_NAMES]
    all_verified = all(item["verified"] for item in results)
    validation = None
    if manifest_path is not None:
        validation = validate_report_directory(
            directory, manifest_path=manifest_path,
            expected_sha=expected_sha or "", expected_run_id=expected_run_id or "",
            expected_job_outcome=expected_job_outcome or "",
        )
    valid = all_verified and validation is not None and validation["valid"]
    if valid:
        status = "GITHUB_ARTIFACT_PROVENANCE_AND_EVIDENCE_VALIDATED_LIMITED_SCOPE"
    elif all_verified and validation is None:
        status = "GITHUB_ARTIFACT_PROVENANCE_VERIFIED_EVIDENCE_VALIDATION_REQUIRED"
    else:
        status = "GITHUB_ARTIFACT_PROVENANCE_REJECTED"
    return {
        "status": status,
        "artifact_count": len(results),
        "all_artifacts_verified": all_verified,
        "detailed_evidence_validated": validation is not None and validation["valid"],
        "evidence_validation": validation,
        "workflow_execution_semantics_independently_audited": False,
        "suite_command_execution_independently_proven": False,
        "candidate_release_readiness_certified": False,
        "verification_scope": (
            "Cryptographic digest and repository/signer workflow identity for all report files, "
            "plus structural validation of candidate/run/mandatory-suite outcomes. "
            "Test assertion correctness and release readiness are not certified."
        ),
        "artifacts": results,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report-dir", type=Path, required=True)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--expected-sha")
    parser.add_argument("--expected-run-id")
    parser.add_argument("--expected-job-outcome")
    parser.add_argument("--gh", default="gh")
    args = parser.parse_args(argv)
    if args.manifest and not all((args.expected_sha, args.expected_run_id, args.expected_job_outcome)):
        parser.error("--manifest requires --expected-sha, --expected-run-id and --expected-job-outcome")
    result = verify_report_directory(
        args.report_dir, gh=args.gh, manifest_path=args.manifest,
        expected_sha=args.expected_sha, expected_run_id=args.expected_run_id,
        expected_job_outcome=args.expected_job_outcome,
    )
    print(json.dumps(result, indent=2))
    return 0 if result["all_artifacts_verified"] and result["evidence_validation"] is not None and result["evidence_validation"]["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
