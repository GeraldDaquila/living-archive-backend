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
