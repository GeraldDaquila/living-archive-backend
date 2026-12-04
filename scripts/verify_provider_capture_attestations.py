#!/usr/bin/env python3
"""Verify GitHub-signed provenance for Provider Bank matched-pair capture artifacts.

This establishes artifact digest integrity and that the specified repository
workflow attested the artifact. It does NOT independently prove provider
invocation truth, semantic quality, or candidate efficacy. Those claims remain
bounded by the trusted workflow/source review and capture implementation.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Sequence

REPOSITORY = "GeraldDaquila/living-archive-backend"
SIGNER_WORKFLOW = (
    "GeraldDaquila/living-archive-backend/"
    ".github/workflows/objective-integrity-matched-pair.yml"
)
MINIMUM_GH_VERSION = (2, 102, 0)


def _gh_version_supported(gh: str) -> tuple[bool, str]:
    try:
        completed = subprocess.run(
            [gh, "version"], check=False, capture_output=True, text=True, timeout=20
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, f"gh_version_unavailable: {exc}"
    if completed.returncode != 0:
        return False, "gh_version_command_failed"
    match = re.search(r"^gh version (\\d+)\\.(\\d+)\\.(\\d+)", completed.stdout.strip())
    if not match:
        return False, "gh_version_output_unrecognized"
    version = tuple(int(part) for part in match.groups())
    if version < MINIMUM_GH_VERSION:
        return False, f"gh_version_unsupported: {'.'.join(map(str, version))}; require >=2.102.0"
    return True, ".".join(map(str, version))


REQUIRED_ARTIFACTS = (
    "matched-pair-evidence.json",
    "blind-review-package.json",
    "unblinding-key.json",
    "paired-evaluation-template.json",
)


def verify_artifact(path: Path, *, gh: str = "gh") -> dict:
    supported, version_detail = _gh_version_supported(gh)
    if not supported:
        return {"artifact": str(path), "verified": False, "reason": version_detail}
    if not path.is_file():
        return {"artifact": str(path), "verified": False, "reason": "artifact_missing"}
    # Verify a private byte-for-byte snapshot, not the mutable source path.
    # This closes the replacement race between CLI file access and our digest check.
    try:
        artifact_bytes_before = path.read_bytes()
    except OSError as exc:
        return {
            "artifact": str(path), "verified": False,
            "reason": "artifact_read_failed", "detail": str(exc),
        }
    try:
        with tempfile.NamedTemporaryFile(prefix="capture-attestation-", suffix=path.suffix) as snapshot:
            snapshot.write(artifact_bytes_before)
            snapshot.flush()
            command = [
                gh, "attestation", "verify", snapshot.name,
                "--repo", REPOSITORY,
                "--signer-workflow", SIGNER_WORKFLOW,
                "--format", "json",
            ]
            completed = subprocess.run(
                command, check=False, capture_output=True, text=True, timeout=120
            )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {
            "artifact": str(path), "verified": False,
            "reason": "attestation_verifier_unavailable",
            "detail": str(exc),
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
    # Bind the parsed verification result to the exact artifact and require
    # evidence of the verified signing certificate; never trust array presence.
    try:
        artifact_bytes_after = path.read_bytes()
    except OSError as exc:
        return {
            "artifact": str(path), "verified": False,
            "reason": "artifact_read_failed", "detail": str(exc),
        }
    if artifact_bytes_after != artifact_bytes_before:
        return {
            "artifact": str(path), "verified": False,
            "reason": "artifact_changed_during_verification",
        }
    expected_digest = hashlib.sha256(artifact_bytes_before).hexdigest()
    matching_results = []
    for entry in verified:
        if not isinstance(entry, dict):
            continue
        result = entry.get("verificationResult")
        if not isinstance(result, dict):
            continue
        # The official gh attestation verify --format json schema places
        # certificate and statement directly under verificationResult.
        verification = result
        signature = verification.get("signature")
        signature = signature if isinstance(signature, dict) else {}
        certificate = signature.get("certificate")
        statement = verification.get("statement")
        statement = statement if isinstance(statement, dict) else {}
        subjects = statement.get("subject")
        if not isinstance(certificate, dict) or not certificate:
            continue
        if not isinstance(subjects, list):
            continue
        if any(
            isinstance(subject, dict)
            and isinstance(subject.get("digest"), dict)
            and subject["digest"].get("sha256") == expected_digest
            for subject in subjects
        ):
            matching_results.append(entry)
    if not matching_results:
        return {
            "artifact": str(path), "verified": False,
            "reason": "attestation_result_missing_certificate_or_matching_subject_digest",
        }
    return {
        "artifact": str(path), "verified": True,
        "verified_attestation_count": len(matching_results),
        "repository": REPOSITORY,
        "signer_workflow": SIGNER_WORKFLOW,
    }


def verify_capture_directory(directory: Path, *, gh: str = "gh") -> dict:
    results = [
        verify_artifact(directory / name, gh=gh)
        for name in REQUIRED_ARTIFACTS
    ]
    all_verified = all(item["verified"] for item in results)
    return {
        "status": (
            "GITHUB_ARTIFACT_PROVENANCE_VERIFIED_LIMITED_SCOPE"
            if all_verified else "GITHUB_ARTIFACT_PROVENANCE_REJECTED"
        ),
        "artifact_count": len(results),
        "all_artifacts_verified": all_verified,
        "trusted_capture_provenance_verified": False,
        "provider_invocation_independently_authenticated": False,
        "semantic_quality_or_efficacy_certified": False,
        "review_authorized": False,
        "verification_scope": (
            "Cryptographic artifact digest and repository/signer workflow identity "
            "only; provider invocation and semantic claims are not independently certified."
        ),
        "artifacts": results,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture-dir", type=Path, required=True)
    parser.add_argument("--gh", default="gh", help="GitHub CLI executable")
    args = parser.parse_args(argv)
    result = verify_capture_directory(args.capture_dir, gh=args.gh)
    print(json.dumps(result, indent=2))
    return 0 if result["all_artifacts_verified"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
