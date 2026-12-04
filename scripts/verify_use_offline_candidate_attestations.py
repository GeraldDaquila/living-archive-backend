#!/usr/bin/env python3
"""Verify GitHub-signed provenance for USE offline candidate evidence.

This verifies the report artifact's digest and that GitHub attested it from the
specific offline candidate workflow in this repository. It does not prove the
truth of commands/results encoded in a report; that claim is bounded by review
of the signer workflow source and its execution semantics.
"""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path
from typing import Sequence

REPOSITORY = "GeraldDaquila/living-archive-backend"
SIGNER_WORKFLOW = (
    "GeraldDaquila/living-archive-backend/"
    ".github/workflows/use-offline-candidate-gate.yml"
)
REPORT_NAMES = ("report.json", "report.md")


def verify_artifact(path: Path, *, gh: str = "gh") -> dict:
    if not path.is_file():
        return {"artifact": str(path), "verified": False, "reason": "artifact_missing"}
    command = [
        gh, "attestation", "verify", str(path),
        "--repo", REPOSITORY,
        "--signer-workflow", SIGNER_WORKFLOW,
        "--format", "json",
    ]
    try:
        completed = subprocess.run(
            command, check=False, capture_output=True, text=True, timeout=120
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {
            "artifact": str(path), "verified": False,
            "reason": "attestation_verifier_unavailable", "detail": str(exc),
        }
    if completed.returncode != 0:
        return {
            "artifact": str(path), "verified": False,
            "reason": "github_attestation_verification_failed",
            "detail": completed.stderr.strip() or completed.stdout.strip(),
        }
    try:
        verified = json.loads(completed.stdout)
    except json.JSONDecodeError:
        return {
            "artifact": str(path), "verified": False,
            "reason": "attestation_verifier_output_invalid_json",
        }
    if not isinstance(verified, list) or not verified:
        return {
            "artifact": str(path), "verified": False,
            "reason": "attestation_verifier_returned_no_verified_statement",
        }
    # A zero exit code and nonempty JSON array are not sufficient evidence if
    # the output is malformed or lacks the verification result structure.
    # GitHub CLI documents verificationResult.signature.certificate,
    # verificationResult.verifiedTimestamps, and verificationResult.statement.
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
    return {
        "artifact": str(path), "verified": True,
        "verified_attestation_count": len(verified),
        "repository": REPOSITORY,
        "signer_workflow": SIGNER_WORKFLOW,
        "verification_output_structure_checked": True,
    }


def verify_report_directory(directory: Path, *, gh: str = "gh") -> dict:
    results = [verify_artifact(directory / name, gh=gh) for name in REPORT_NAMES]
    all_verified = all(item["verified"] for item in results)
    return {
        "status": (
            "GITHUB_ARTIFACT_PROVENANCE_VERIFIED_LIMITED_SCOPE"
            if all_verified else "GITHUB_ARTIFACT_PROVENANCE_REJECTED"
        ),
        "artifact_count": len(results),
        "all_artifacts_verified": all_verified,
        "workflow_execution_semantics_independently_audited": False,
        "suite_command_execution_independently_proven": False,
        "candidate_release_readiness_certified": False,
        "verification_scope": (
            "Cryptographic artifact digest and repository/signer workflow identity only. "
            "This verifier does not independently prove the report's assertions."
        ),
        "artifacts": results,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report-dir", type=Path, required=True)
    parser.add_argument("--gh", default="gh", help="GitHub CLI executable")
    args = parser.parse_args(argv)
    result = verify_report_directory(args.report_dir, gh=args.gh)
    print(json.dumps(result, indent=2))
    return 0 if result["all_artifacts_verified"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
