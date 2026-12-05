#!/usr/bin/env python3
"""Run mandatory full-offline manifest suites with bounded, SHA-bound evidence.

This runner executes source-controlled manifest commands in isolated CI only.
It records command exit outcomes; it does not authenticate run provenance or
claim live release readiness. Commands are executed via bash for documented
wildcard/compound command compatibility.
"""
from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

try:
    from validate_use_offline_suite_manifest import mandatory_suite_ids, validate_manifest, validate_evidence
except ImportError:
    from scripts.validate_use_offline_suite_manifest import mandatory_suite_ids, validate_manifest, validate_evidence


def run_manifest(manifest_path: Path, candidate_sha: str, output_path: Path) -> dict:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    errors = validate_manifest(manifest)
    if errors:
        raise ValueError("invalid manifest: " + "; ".join(errors))
    if len(candidate_sha) != 40 or any(c not in "0123456789abcdefABCDEF" for c in candidate_sha):
        raise ValueError("candidate_sha must be a full hexadecimal commit SHA")

    required = mandatory_suite_ids(manifest, "full_offline_suite")
    suite_records = {}
    overall = "PASS"
    for suite in manifest["suites"]:
        suite_id = suite["id"]
        if suite_id not in required:
            continue
        started = time.time()
        suite_deadline = time.monotonic() + int(suite["timeout_minutes"]) * 60
        commands = []
        suite_status = "PASS"
        for command in suite["commands"]:
            process = None
            try:
                remaining_seconds = suite_deadline - time.monotonic()
                if remaining_seconds <= 0:
                    raise subprocess.TimeoutExpired(command, int(suite["timeout_minutes"]) * 60)
                process = subprocess.Popen(
                    ["bash", "-o", "pipefail", "-c", command],
                    text=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    env=os.environ.copy(),
                    start_new_session=True,
                )
                try:
                    stdout, stderr = process.communicate(timeout=remaining_seconds)
                    record = {
                        "command": command,
                        "exit_code": process.returncode,
                        "stdout": stdout[-12000:],
                        "stderr": stderr[-12000:],
                        "status": "PASS" if process.returncode == 0 else "FAIL",
                    }
                except subprocess.TimeoutExpired as exc:
                    # Kill the whole session/process group, not only bash; command
                    # scripts can spawn children that otherwise outlive the gate.
                    stdout, stderr = "", ""
                    if process is not None:
                        try:
                            os.killpg(process.pid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
                        stdout, stderr = process.communicate()
                    record = {
                        "command": command,
                        "exit_code": None,
                        "stdout": str(stdout or exc.stdout or "")[-12000:],
                        "stderr": str(stderr or exc.stderr or "")[-12000:],
                        "status": "TIMEOUT",
                    }
            except subprocess.TimeoutExpired as exc:
                # Suite deadline expired before a command process could start.
                record = {
                    "command": command,
                    "exit_code": None,
                    "stdout": str(exc.stdout or "")[-12000:],
                    "stderr": str(exc.stderr or "")[-12000:],
                    "status": "TIMEOUT",
                }
            commands.append(record)
            if record["status"] != "PASS":
                suite_status = record["status"]
                break
        suite_records[suite_id] = {
            "status": suite_status,
            "candidate_sha": candidate_sha,
            "run_id": os.environ.get("GITHUB_RUN_ID", "local-unverified"),
            "completed_at": datetime.now(timezone.utc).isoformat(),
            "started_at_epoch": started,
            "duration_seconds": round(time.time() - started, 2),
            "commands": commands,
        }
        if suite_status != "PASS":
            overall = "FAIL_CLOSED"
            # Continue to collect evidence for later suites; do not short-circuit.

    report = {
        "schema_version": "1.0.0",
        "candidate_sha": candidate_sha,
        "scope": "manifest mandatory full-offline suites only",
        "overall_status": overall,
        "release_readiness": "NOT_ESTABLISHED",
        "live_services_touched": False,
        "suite_count": len(suite_records),
        "results": suite_records,
    }
    envelope_errors = validate_evidence(manifest, report, candidate_sha, scope="full_offline_suite")
    if envelope_errors:
        report["overall_status"] = "FAIL_CLOSED"
        report["evidence_validation_errors"] = envelope_errors
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=Path("docs/engineering/use-offline-candidate-suite-manifest.v1.json"))
    parser.add_argument("--candidate-sha", required=True)
    parser.add_argument("--output", type=Path, default=Path("candidate-evidence/full-suite-report.json"))
    args = parser.parse_args()
    try:
        report = run_manifest(args.manifest, args.candidate_sha, args.output)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 2
    print(json.dumps({key: report[key] for key in ("candidate_sha", "overall_status", "suite_count", "release_readiness")}, indent=2))
    return 0 if report["overall_status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
