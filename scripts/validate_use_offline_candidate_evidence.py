#!/usr/bin/env python3
"""Validate summary and detailed offline candidate evidence before attestation."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

try:
    from validate_use_offline_suite_manifest import (
        mandatory_suite_ids, validate_evidence, validate_manifest,
    )
except ImportError:
    from scripts.validate_use_offline_suite_manifest import (
        mandatory_suite_ids, validate_evidence, validate_manifest,
    )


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
        results: Any = detailed.get("results")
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
                    or isinstance(command.get("exit_code"), bool)
                    or not isinstance(command.get("exit_code"), int)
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


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report-dir", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--expected-sha", required=True)
    parser.add_argument("--expected-run-id", required=True)
    parser.add_argument("--expected-job-outcome", required=True)
    args = parser.parse_args()
    result = validate_report_directory(
        args.report_dir, manifest_path=args.manifest, expected_sha=args.expected_sha,
        expected_run_id=args.expected_run_id, expected_job_outcome=args.expected_job_outcome,
    )
    print(json.dumps(result, indent=2))
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
