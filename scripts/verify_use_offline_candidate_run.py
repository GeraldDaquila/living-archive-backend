#!/usr/bin/env python3
"""Verify GitHub Actions run metadata and named offline-gate job/step outcomes.

This queries GitHub via gh CLI; it validates reported run/job status and identity,
not the truth of test assertions or release readiness.
"""
from __future__ import annotations

import argparse
import json
import subprocess
from typing import Sequence

REPOSITORY = "GeraldDaquila/living-archive-backend"
WORKFLOW_NAME = "USE Offline Candidate Gate"
REQUIRED_JOB = "Offline registry, Guide and safety QA"
ATTESTATION_JOB = "Attest validated report (no candidate code)"
EXPECTED_JOBS = {REQUIRED_JOB, ATTESTATION_JOB}
QA_JOB_STEPS = (
    "Checkout exact candidate commit",
    "Verify candidate SHA is pinned",
    "Set up Python",
    "Install repository test dependencies",
    "Checkout exact candidate commit",
    "Verify candidate SHA is pinned",
    "Compile candidate runtime and QA scripts",
    "Validate Gold Star registry",
    "General Guide composition QA",
    "HRN relational-return QA",
    "Local API smoke contracts (offline)",
    "Guide and registry regression suite",
    "Deterministic safety boundary QA",
    "Safety state-machine regressions",
    "Verify evidence-attestation verifier contract",
    "Execute mandatory full-offline manifest suites",
    "Write SHA-bound candidate evidence report",
    "Upload SHA-bound candidate evidence report",
)
    "Checkout exact candidate commit",
    "Verify candidate SHA is pinned",
    "Compile candidate runtime and QA scripts",
    "Validate Gold Star registry",
    "General Guide composition QA",
    "HRN relational-return QA",
    "Local API smoke contracts (offline)",
    "Guide and registry regression suite",
    "Deterministic safety boundary QA",
    "Safety state-machine regressions",
    "Verify evidence-attestation verifier contract",
    "Execute mandatory full-offline manifest suites",
    "Write SHA-bound candidate evidence report",
    "Upload SHA-bound candidate evidence report",
)


def verify_run(
    run_id: int,
    expected_sha: str,
    *,
    expected_head_branch: str | None = None,
    expected_pr_number: int | None = None,
    expected_base_branch: str | None = None,
    gh: str = "gh",
) -> dict:
    if isinstance(run_id, bool) or not isinstance(run_id, int) or run_id <= 0:
        return {"verified": False, "reason": "invalid_run_id"}
    if (
        not isinstance(expected_sha, str) or len(expected_sha) != 40
        or any(c not in "0123456789abcdefABCDEF" for c in expected_sha)
    ):
        return {"verified": False, "reason": "invalid_expected_sha"}
    if (
        isinstance(expected_pr_number, bool)
        or not isinstance(expected_pr_number, int)
        or expected_pr_number <= 0
    ):
        return {"verified": False, "reason": "invalid_expected_pr_number"}
    if not isinstance(expected_base_branch, str) or not expected_base_branch.strip():
        return {"verified": False, "reason": "invalid_expected_base_branch"}
    if not isinstance(expected_head_branch, str) or not expected_head_branch.strip():
        return {"verified": False, "reason": "invalid_expected_head_branch"}
    command = [
        gh, "run", "view", str(run_id), "--repo", REPOSITORY,
        "--json", "databaseId,name,workflowName,event,status,conclusion,headSha,headBranch,pullRequests,jobs",
    ]
    try:
        proc = subprocess.run(command, check=False, capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"verified": False, "reason": "github_run_query_unavailable", "detail": str(exc)}
    if proc.returncode != 0:
        return {
            "verified": False, "reason": "github_run_query_failed",
            "detail": proc.stderr.strip() or proc.stdout.strip(),
        }
    try:
        run = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {"verified": False, "reason": "github_run_query_invalid_json"}
    if not isinstance(run, dict):
        return {"verified": False, "reason": "github_run_record_not_object"}

    checks = {
        "run_id_matches": run.get("databaseId") == run_id,
        "workflow_name_matches": run.get("workflowName") == WORKFLOW_NAME,
        "event_is_pull_request": run.get("event") == "pull_request",
        "run_completed": run.get("status") == "completed",
        "run_conclusion_success": run.get("conclusion") == "success",
        "candidate_sha_matches": run.get("headSha") == expected_sha,
        "branch_matches": isinstance(expected_head_branch, str) and bool(expected_head_branch) and run.get("headBranch") == expected_head_branch,
    }
    pull_requests = run.get("pullRequests")
    valid_pr_expectation = (
        isinstance(expected_pr_number, int)
        and not isinstance(expected_pr_number, bool)
        and expected_pr_number > 0
        and isinstance(expected_base_branch, str)
        and bool(expected_base_branch.strip())
    )
    matching_prs = (
        [
            item for item in pull_requests
            if isinstance(item, dict)
            and item.get("number") == expected_pr_number
            and isinstance(item.get("baseRefName"), str)
            and item.get("baseRefName") == expected_base_branch
            and isinstance(item.get("headRefName"), str)
            and item.get("headRefName") == expected_head_branch
        ]
        if isinstance(pull_requests, list) else []
    )
    checks["expected_pr_identity_valid"] = valid_pr_expectation and len(matching_prs) == 1
    checks["pull_request_identity_unique"] = (
        isinstance(pull_requests, list)
        and len(pull_requests) == 1
        and len(matching_prs) == 1
    )
    jobs = run.get("jobs")
    job_names = [item.get("name") for item in jobs if isinstance(item, dict)] if isinstance(jobs, list) else []
    checks["expected_job_inventory_exact"] = (
        isinstance(jobs, list)
        and len(jobs) == len(EXPECTED_JOBS)
        and len(job_names) == len(jobs)
        and set(job_names) == EXPECTED_JOBS
    )
    matching_jobs = [item for item in jobs if isinstance(item, dict) and item.get("name") == REQUIRED_JOB] if isinstance(jobs, list) else []
    job = matching_jobs[0] if len(matching_jobs) == 1 else None
    checks["required_job_unique"] = len(matching_jobs) == 1
    checks["required_job_present"] = job is not None
    checks["required_job_completed_successfully"] = bool(
        job and job.get("status") == "completed" and job.get("conclusion") == "success"
    )
    steps = job.get("steps") if isinstance(job, dict) else None
    step_by_name = {
        item.get("name"): item for item in steps
        if isinstance(item, dict) and isinstance(item.get("name"), str)
    } if isinstance(steps, list) else {}
    required_step_counts = {
        name: sum(1 for item in steps if isinstance(item, dict) and item.get("name") == name)
        for name in REQUIRED_STEPS
    } if isinstance(steps, list) else {}
    checks["required_steps_unique"] = all(count == 1 for count in required_step_counts.values())
    checks["qa_step_inventory_exact"] = (
        isinstance(steps, list)
        and len(steps) == len(QA_JOB_STEPS)
        and all(isinstance(item, dict) and isinstance(item.get("name"), str) for item in steps)
        and [item.get("name") for item in steps] == list(QA_JOB_STEPS)
    )
    missing_or_failed = [
        name for name in REQUIRED_STEPS
        if name not in step_by_name
        or step_by_name[name].get("status") != "completed"
        or step_by_name[name].get("conclusion") != "success"
    ]
    checks["required_steps_completed_successfully"] = not missing_or_failed

    attest_jobs = [item for item in jobs if isinstance(item, dict) and item.get("name") == ATTESTATION_JOB] if isinstance(jobs, list) else []
    attest_job = attest_jobs[0] if len(attest_jobs) == 1 else None
    checks["attestation_job_unique"] = len(attest_jobs) == 1
    checks["attestation_job_present"] = attest_job is not None
    checks["attestation_job_completed_successfully"] = bool(
        attest_job and attest_job.get("status") == "completed" and attest_job.get("conclusion") == "success"
    )
    attest_steps = attest_job.get("steps") if isinstance(attest_job, dict) else None
    attest_step_by_name = {
        item.get("name"): item for item in attest_steps
        if isinstance(item, dict) and isinstance(item.get("name"), str)
    } if isinstance(attest_steps, list) else {}
    required_attestation_steps = (
        "Download candidate evidence artifact only",
        "Validate reports and manifest as data only",
        "Attest candidate evidence and manifest with GitHub provenance",
    )
    required_attestation_step_counts = {
        name: sum(1 for item in attest_steps if isinstance(item, dict) and item.get("name") == name)
        for name in required_attestation_steps
    } if isinstance(attest_steps, list) else {}
    checks["required_attestation_steps_unique"] = all(
        count == 1 for count in required_attestation_step_counts.values()
    )
    checks["attestation_step_inventory_exact"] = (
        isinstance(attest_steps, list)
        and len(attest_steps) == len(required_attestation_steps)
        and all(isinstance(item, dict) and isinstance(item.get("name"), str) for item in attest_steps)
        and [item.get("name") for item in attest_steps] == list(required_attestation_steps)
    )
    missing_or_failed_attestation_steps = [
        name for name in required_attestation_steps
        if name not in attest_step_by_name
        or attest_step_by_name[name].get("status") != "completed"
        or attest_step_by_name[name].get("conclusion") != "success"
    ]
    checks["required_attestation_steps_completed_successfully"] = not missing_or_failed_attestation_steps
    return {
        "verified": all(checks.values()),
        "status": "GITHUB_ACTIONS_RUN_AND_JOB_EVIDENCE_VERIFIED" if all(checks.values()) else "GITHUB_ACTIONS_RUN_EVIDENCE_REJECTED",
        "repository": REPOSITORY,
        "run_id": run_id,
        "expected_candidate_sha": expected_sha,
        "checks": checks,
        "failed_or_missing_steps": missing_or_failed,
        "failed_or_missing_attestation_steps": missing_or_failed_attestation_steps,
        "scope_limitations": [
            "GitHub API/CLI run metadata and reported job/step conclusions only",
            "does not prove the semantic correctness of test assertions",
            "does not authenticate report contents beyond separately verified artifact attestations",
            "does not certify live release readiness",
        ],
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", type=int, required=True)
    parser.add_argument("--candidate-sha", required=True)
    parser.add_argument("--expected-head-branch", required=True, help="PR source/head branch (not the target/base branch)")
    parser.add_argument("--expected-pr-number", type=int, required=True)
    parser.add_argument("--expected-base-branch", required=True)
    parser.add_argument("--gh", default="gh")
    args = parser.parse_args(argv)
    result = verify_run(
        args.run_id,
        args.candidate_sha,
        expected_head_branch=args.expected_head_branch,
        expected_pr_number=args.expected_pr_number,
        expected_base_branch=args.expected_base_branch,
        gh=args.gh,
    )
    print(json.dumps(result, indent=2))
    return 0 if result["verified"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
