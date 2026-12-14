#!/usr/bin/env python3
"""Run the live guide evaluator with a hard deadline and guaranteed failure evidence."""
from __future__ import annotations
import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

EVALUATOR_GOLD_STANDARD_LIMIT = 6


def atomic_write_json(path, payload):
    """Write report to a temporary file and atomically publish it."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    try:
        temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        temporary.replace(path)
    finally:
        # A failed write/replace must not leave an abandoned temp artifact.
        # Preserve the original publication exception if cleanup also fails.
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass

def now():
    return datetime.now(timezone.utc).isoformat()


def text_tail(value, limit=8000):
    """Decode subprocess output safely and retain a bounded diagnostic tail."""
    if value is None:
        return ""
    if isinstance(value, bytes):
        value = value.decode("utf-8", errors="replace")
    return str(value)[-limit:]



def validate_source_evidence(report, expected_source_hashes, expected_source_commits):
    """Reject reports whose suite/registry evidence differs from this checkout."""
    if not isinstance(report, dict):
        raise ValueError("report root must be an object")
    for field, digest in expected_source_hashes.items():
        if report.get(field) != digest:
            raise ValueError(f"report source hash does not match runner checkout: {field}")
    for field, commit in expected_source_commits.items():
        if report.get(field) != commit:
            raise ValueError(f"report source commit does not match runner checkout: {field}")
    return True


def validate_completed_report(report, expected_commit, expected_case_ids=None, expected_gold_ids=None, expected_heldout_ids=None, expected_sequence=None):
    """Admit only a complete, terminal, internally reconciled evaluator report."""
    if not isinstance(report, dict):
        raise ValueError("report root must be an object")
    required = ("report_schema_version", "checkpoint_state", "git_commit", "runtime_identity", "gold_standard_count", "heldout_count", "results", "provider_probe", "summary")
    missing = [key for key in required if key not in report]
    if missing:
        raise ValueError(f"missing required report fields: {missing}")
    if report.get("report_schema_version") != "1.2.0":
        raise ValueError("unsupported evaluator report schema")
    if report.get("checkpoint_state") != "COMPLETED":
        raise ValueError("report checkpoint_state must be COMPLETED")
    if report.get("status") != "EVALUATION_COMPLETED_HUMAN_REVIEW_PENDING":
        raise ValueError("report status must explicitly indicate completed evaluation with human review pending")
    if report.get("git_commit") != expected_commit:
        raise ValueError("evaluator report commit does not match expected runner commit")
    runtime = report.get("runtime_identity")
    if not isinstance(runtime, dict) or runtime.get("deployment_commit_sha") != expected_commit:
        raise ValueError("runtime deployment SHA does not match expected commit")
    results = report.get("results")
    if not isinstance(results, list):
        raise ValueError("results must be a list")
    gold_count, held_count = report.get("gold_standard_count"), report.get("heldout_count")
    if any(not isinstance(value, int) or isinstance(value, bool) or value < 0 for value in (gold_count, held_count)):
        raise ValueError("declared workload counts must be non-negative integers")
    expected_total = gold_count + held_count
    if expected_total < 1 or len(results) != expected_total:
        raise ValueError("result count does not reconcile with declared workload counts")
    ids = []
    for index, result in enumerate(results):
        if not isinstance(result, dict):
            raise ValueError(f"result {index} must be an object")
        case_id, split, checks = result.get("benchmark_id"), result.get("split"), result.get("checks")
        if not isinstance(case_id, str) or not case_id.strip():
            raise ValueError(f"result {index} missing benchmark/case ID")
        if split not in {"gold_standard", "held_out"}:
            raise ValueError(f"result {index} has invalid split")
        if not isinstance(checks, list) or not checks:
            raise ValueError(f"result {index} must contain checks")
        if any(not isinstance(item, dict) or not isinstance(item.get("passed"), bool) for item in checks):
            raise ValueError(f"result {index} contains malformed check")
        recomputed = all(item["passed"] for item in checks)
        if result.get("passed") is not recomputed:
            raise ValueError(f"result {index} passed flag does not match its checks")
        ids.append(case_id)
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate result case IDs")
    if expected_sequence is not None:
        observed_sequence = [(item["benchmark_id"], item["split"]) for item in results]
        if any(
            not isinstance(item, (tuple, list)) or len(item) != 2
            or not isinstance(item[0], str) or not item[0].strip()
            or item[1] not in {"gold_standard", "held_out"}
            for item in expected_sequence
        ):
            raise ValueError("expected result sequence contains malformed entries")
        if len(expected_sequence) != len(set(tuple(item) for item in expected_sequence)):
            raise ValueError("expected result sequence contains duplicate entries")
        if observed_sequence != [tuple(item) for item in expected_sequence]:
            raise ValueError("result sequence does not match the evaluator's prescribed workload order")
    if expected_case_ids is not None:
        if any(not isinstance(value, str) or not value.strip() for value in expected_case_ids):
            raise ValueError("expected workload contains a missing or invalid case ID")
        if len(expected_case_ids) != len(set(expected_case_ids)):
            raise ValueError("expected workload contains duplicate case IDs")
        if set(ids) != set(expected_case_ids):
            raise ValueError("result case IDs do not match the exact expected evaluation workload")
    gold = [item for item in results if item["split"] == "gold_standard"]
    held = [item for item in results if item["split"] == "held_out"]
    if expected_gold_ids is not None:
        if any(not isinstance(value, str) or not value.strip() for value in expected_gold_ids):
            raise ValueError("expected Gold Standard workload contains a missing or invalid ID")
        if len(expected_gold_ids) != len(set(expected_gold_ids)):
            raise ValueError("expected Gold Standard workload contains duplicate IDs")
        if {item["benchmark_id"] for item in gold} != set(expected_gold_ids):
            raise ValueError("Gold Standard result IDs do not match the expected Gold Standard workload")
    if expected_heldout_ids is not None:
        if any(not isinstance(value, str) or not value.strip() for value in expected_heldout_ids):
            raise ValueError("expected held-out workload contains a missing or invalid ID")
        if len(expected_heldout_ids) != len(set(expected_heldout_ids)):
            raise ValueError("expected held-out workload contains duplicate IDs")
        if {item["benchmark_id"] for item in held} != set(expected_heldout_ids):
            raise ValueError("held-out result IDs do not match the expected held-out workload")
    if len(gold) != report.get("gold_standard_count") or len(held) != report.get("heldout_count"):
        raise ValueError("split counts do not reconcile with declared workload")
    probe = report.get("provider_probe")
    probe_checks = probe.get("provider_probe_checks") if isinstance(probe, dict) else None
    if not isinstance(probe_checks, list) or not probe_checks:
        raise ValueError("provider probe checks are missing or empty")
    if any(not isinstance(item, dict) or not isinstance(item.get("passed"), bool) for item in probe_checks):
        raise ValueError("provider probe contains malformed checks")
    summary = report.get("summary")
    if not isinstance(summary, dict):
        raise ValueError("summary must be an object")
    expected_summary = {
        "gold_standards_passed": sum(item["passed"] for item in gold),
        "gold_standards_total": len(gold),
        "heldout_passed": sum(item["passed"] for item in held),
        "heldout_total": len(held),
        "failed_gold_standard_ids": [item["benchmark_id"] for item in gold if not item["passed"]],
        "failed_heldout_ids": [item["benchmark_id"] for item in held if not item["passed"]],
    }
    for key, value in expected_summary.items():
        if summary.get(key) != value:
            raise ValueError(f"summary field {key} does not reconcile with results")
    overall = all(item["passed"] for item in results) and all(item["passed"] for item in probe_checks)
    if summary.get("overall_pass") is not overall or summary.get("overall_acceptance_pass") is not overall:
        raise ValueError("overall pass flags do not reconcile with result and probe checks")
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--output", default="artifacts/guide-live-evaluation-report.json")
    parser.add_argument("--deadline-seconds", type=int, default=2100)
    args = parser.parse_args()
    if args.deadline_seconds < 60:
        parser.error("--deadline-seconds must be at least 60; runner enforces a minimum 60-second timeout")
    effective_deadline_seconds = args.deadline_seconds
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    # Remove prior-run output before launch so a failed evaluator cannot reuse stale evidence.
    try:
        output.unlink(missing_ok=True)
        # Remove abandoned atomic-write temp left by a prior killed run.
        output.with_name(output.name + ".tmp").unlink(missing_ok=True)
    except OSError as exc:
        parser.error(f"Cannot establish fresh report output path: {exc}")
    started = now()
    command = [
        sys.executable, "scripts/guide_candidate_live_evaluation.py",
        "--base-url", args.base_url, "--output", str(output),
        "--max-gold-standards", str(EVALUATOR_GOLD_STANDARD_LIMIT),
    ]
    try:
        completed = subprocess.run(
            command, timeout=effective_deadline_seconds, check=False,
            capture_output=True, text=True, errors="replace",
        )
        evaluator_stdout = text_tail(completed.stdout)
        evaluator_stderr = text_tail(completed.stderr)
        if evaluator_stdout:
            print(evaluator_stdout, end="" if evaluator_stdout.endswith("\n") else "\n")
        if evaluator_stderr:
            print(evaluator_stderr, file=sys.stderr, end="" if evaluator_stderr.endswith("\n") else "\n")
        # The evaluator can fail publishing its final report after an IN_PROGRESS
        # checkpoint exists. Do not downgrade that fatal publication failure to
        # an ordinary partial-checkpoint outcome.
        if "FATAL_REPORT_PUBLICATION_FAILURE:" in evaluator_stderr:
            print(
                "FATAL_REPORT_PUBLICATION_FAILURE: evaluator reported report-publication failure; retained checkpoint is diagnostic only.",
                file=sys.stderr,
            )
            return 2
        if output.exists():
            try:
                report = json.loads(output.read_text(encoding="utf-8"))
                if completed.returncode == 0:
                    if report.get("checkpoint_state") != "COMPLETED":
                        raise ValueError("zero exit code requires a terminal COMPLETED evaluator report")
                    expected_commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
                    evaluator_path = Path("docs/qa/guide_learning_evaluation_set.json")
                    critical_path = Path("docs/qa/guide_live_critical_evaluation_cases.json")
                    registry_path = Path("docs/qa/gold_standard_registry.json")
                    evaluator = json.loads(evaluator_path.read_text(encoding="utf-8"))
                    critical = json.loads(critical_path.read_text(encoding="utf-8"))
                    registry = json.loads(registry_path.read_text(encoding="utf-8"))
                    expected_source_hashes = {
                        "evaluation_suite_file_sha256": hashlib.sha256(evaluator_path.read_bytes()).hexdigest(),
                        "critical_evaluation_suite_file_sha256": hashlib.sha256(critical_path.read_bytes()).hexdigest(),
                        "registry_file_sha256": hashlib.sha256(registry_path.read_bytes()).hexdigest(),
                    }
                    expected_source_commits = {
                        "evaluation_suite_file_commit": subprocess.check_output(
                            ["git", "log", "-1", "--format=%H", "--", str(evaluator_path)], text=True
                        ).strip(),
                        "critical_evaluation_suite_file_commit": subprocess.check_output(
                            ["git", "log", "-1", "--format=%H", "--", str(critical_path)], text=True
                        ).strip(),
                        "registry_file_commit": subprocess.check_output(
                            ["git", "log", "-1", "--format=%H", "--", str(registry_path)], text=True
                        ).strip(),
                    }
                    validate_source_evidence(report, expected_source_hashes, expected_source_commits)
                    eligible = [item for item in registry.get("records", []) if item.get("subsystem") == "general-purpose-guide" and item.get("status") in {"USER_APPROVED_GOLD_STANDARD", "FROZEN_REFERENCE_ONLY"} and item.get("query") and item.get("expected_response")]
                    limit = report.get("max_gold_standards")
                    if limit != EVALUATOR_GOLD_STANDARD_LIMIT:
                        raise ValueError("report max_gold_standards does not match runner-pinned evaluator workload limit")
                    ordered = sorted(eligible, key=lambda item: str(item.get("benchmark_id") or item.get("query") or ""))
                    if len(ordered) <= limit:
                        selected = ordered
                    elif limit == 1:
                        selected = [ordered[len(ordered) // 2]]
                    else:
                        selected = [ordered[round(index * (len(ordered) - 1) / (limit - 1))] for index in range(limit)]
                    gold_ids = [item.get("benchmark_id") for item in selected]
                    heldout_ids = [item.get("case_id") for item in evaluator.get("cases", [])] + [item.get("case_id") for item in critical.get("cases", [])]
                    expected_ids = gold_ids + heldout_ids
                    priority_ids = (
                        "heldout-community-rule-design-transfer-001",
                        "heldout-transparency-trust-relational-synthesis-001",
                        "heldout-humility-spiritual-maturity-nearmiss-001",
                    )
                    heldout_cases = evaluator.get("cases", []) + critical.get("cases", [])
                    heldout_by_id = {
                        item.get("case_id"): item for item in heldout_cases
                        if isinstance(item, dict) and item.get("case_id")
                    }
                    priority_sequence = [
                        (case_id, "held_out") for case_id in priority_ids
                        if case_id in heldout_by_id
                    ]
                    remaining_heldout_sequence = [
                        (item.get("case_id"), "held_out")
                        for item in heldout_cases
                        if isinstance(item, dict) and item.get("case_id") not in priority_ids
                    ]
                    expected_sequence = (
                        priority_sequence
                        + [(case_id, "gold_standard") for case_id in gold_ids]
                        + remaining_heldout_sequence
                    )
                    validate_completed_report(
                        report, expected_commit, expected_ids,
                        expected_gold_ids=gold_ids, expected_heldout_ids=heldout_ids,
                        expected_sequence=expected_sequence,
                    )
                summary_for_pass = report.get("summary")
                if not isinstance(summary_for_pass, dict):
                    raise ValueError("terminal report summary must be an object before pass calculation")
                provider_probe_for_pass = report.get("provider_probe")
                if not isinstance(provider_probe_for_pass, dict):
                    raise ValueError("terminal report provider_probe must be an object before pass calculation")
                provider_checks = provider_probe_for_pass.get("provider_probe_checks")
                if not isinstance(provider_checks, list) or not provider_checks:
                    raise ValueError("terminal report provider_probe_checks must be a non-empty list before pass calculation")
                result_checks_pass = (
                    isinstance(report.get("results"), list)
                    and all(
                        isinstance(result, dict)
                        and isinstance(result.get("checks"), list)
                        and bool(result["checks"])
                        and all(isinstance(check, dict) and check.get("passed") is True for check in result["checks"])
                        and result.get("passed") is True
                        for result in report["results"]
                    )
                )
                provider_checks_pass = (
                    isinstance(provider_checks, list) and bool(provider_checks)
                    and all(isinstance(check, dict) and check.get("passed") is True for check in provider_checks)
                )
                # Derive pass from the admitted leaf evidence, never trust a summary flag alone.
                automated_pass = (
                    completed.returncode == 0
                    and result_checks_pass
                    and provider_checks_pass
                    and summary_for_pass.get("overall_pass") is True
                )
                original_checkpoint_state = report.get("checkpoint_state")
                # Runner-owned terminal labels prevent evaluator-provided case fields
                # from masquerading as institutional/owner acceptance.
                report["status"] = (
                    "AUTOMATED_EVALUATION_COMPLETE_HUMAN_REVIEW_PENDING"
                    if automated_pass else
                    "EVALUATOR_COMPLETED_WITH_FAILURE_HUMAN_REVIEW_PENDING"
                )
                for result in report.get("results", []):
                    if isinstance(result, dict):
                        result["checkpoint_only"] = False
                        result["final_acceptance"] = False
                report["runner"] = {
                    "status": "AUTOMATED_EVALUATION_PASS" if automated_pass else "EVALUATOR_FAILED",
                    "started_at": started, "finished_at": now(),
                    "exit_code": completed.returncode,
                    "automated_evaluation_pass": automated_pass,
                    "evidence_classification": (
                        "COMPLETED_DIAGNOSTIC_FAILURE"
                        if original_checkpoint_state == "COMPLETED"
                        else "PARTIAL_CHECKPOINT_ONLY"
                    ),
                    "original_checkpoint_state": original_checkpoint_state,
                    "human_review_status": "PENDING",
                    "acceptance_status": "HUMAN_REVIEW_PENDING",
                    "evaluator_stderr_tail": evaluator_stderr,
                }
                if not automated_pass:
                    report["failure"] = (
                        "Evaluation completed with failing checks; diagnostic results retained."
                        if original_checkpoint_state == "COMPLETED"
                        else "Evaluator exited nonzero with an incomplete checkpoint; retained results are partial evidence only."
                    )
                    report["interpretation"] = (
                        "This report is not acceptance evidence. Review failed checks and visitor outputs."
                        if original_checkpoint_state == "COMPLETED"
                        else "This report is not acceptance evidence. Partial checkpoint results cannot establish a completed evaluation."
                    )
                    if original_checkpoint_state != "COMPLETED":
                        report["summary"]["partial_evidence_only"] = True
                # A heuristic evaluator pass is not human/institutional acceptance.
                if isinstance(report.get("summary"), dict):
                    report["summary"]["overall_acceptance_pass"] = False
                    if not automated_pass:
                        report["summary"]["overall_pass"] = False
                try:
                    atomic_write_json(output, report)
                except OSError as exc:
                    print(
                        f"FATAL_REPORT_PUBLICATION_FAILURE: final evaluator report could not be published: {type(exc).__name__}: {exc}",
                        file=sys.stderr,
                    )
                    return 2
                return completed.returncode
            except (json.JSONDecodeError, OSError, ValueError, TypeError, AttributeError, subprocess.CalledProcessError) as exc:
                report = {
                    "report_schema_version": "runner-failure-3",
                    "status": "BLOCKED_REPORT_VALIDATION",
                    "runner": {
                        "status": "REPORT_REJECTED", "started_at": started, "finished_at": now(),
                        "exit_code": completed.returncode,
                        "evaluator_stdout_tail": evaluator_stdout,
                        "evaluator_stderr_tail": evaluator_stderr,
                    },
                    "summary": {"overall_pass": False, "overall_acceptance_pass": False},
                    "failure": f"Evaluator report failed admission validation: {type(exc).__name__}: {exc}",
                    "interpretation": "This artifact is not acceptance evidence. Inspect evaluator output and repair the report contract.",
                }
                try:
                    atomic_write_json(output, report)
                except OSError as publication_exc:
                    print(
                        f"FATAL_REPORT_PUBLICATION_FAILURE: rejection artifact could not be published; original admission error={type(exc).__name__}: {exc}; publication error={type(publication_exc).__name__}: {publication_exc}",
                        file=sys.stderr,
                    )
                    return 2
                print(json.dumps(report, ensure_ascii=False, indent=2))
                return 1
        report = {
            "report_schema_version": "runner-failure-2",
            "status": "BLOCKED_NO_EVALUATOR_REPORT",
            "runner": {
                "status": "NO_REPORT", "started_at": started, "finished_at": now(),
                "exit_code": completed.returncode,
                "evaluator_stdout_tail": evaluator_stdout,
                "evaluator_stderr_tail": evaluator_stderr,
            },
            "summary": {"overall_pass": False, "overall_acceptance_pass": False},
            "failure": "Evaluator exited without creating its expected report file.",
            "interpretation": "This run is not acceptance evidence. Use the captured evaluator output to identify the exact blocker.",
        }
    except subprocess.TimeoutExpired as exc:
        evaluator_stdout = text_tail(exc.stdout)
        evaluator_stderr = text_tail(exc.stderr)
        # subprocess.run(timeout=...) kills and waits for its child before this
        # handler executes; no evaluator writer remains active while we publish
        # the timeout artifact. Retain that invariant in the timeout evidence.
        if output.exists():
            try:
                report = json.loads(output.read_text(encoding="utf-8"))
                report["status"] = "INTERRUPTED_BY_RUNNER_DEADLINE"
                report["checkpoint_state"] = "INTERRUPTED_BY_RUNNER_DEADLINE"
                # Timeout artifacts may retain case diagnostics, but must not
                # carry evaluator-owned aggregate/provider/acceptance claims.
                for claim in (
                    "overall_pass", "overall_acceptance_pass", "automated_evaluation_pass",
                    "acceptance_status", "human_review_status", "final_acceptance",
                    "accepted", "acceptance", "provider_probe",
                ):
                    report.pop(claim, None)
                # Preserve useful completed-case diagnostics, but explicitly mark
                # every retained result as checkpoint-only, not final acceptance.
                for result in report.get("results", []):
                    if isinstance(result, dict):
                        # A case-level pass is only a diagnostic observation from
                        # an interrupted run, never a completed evaluation result.
                        result["checkpoint_only"] = True
                        result["final_acceptance"] = False
                        result["passed"] = False
                        result["evidence_classification"] = "PARTIAL_CHECKPOINT_ONLY"
                report["runner"] = {
                    "status": "TIMED_OUT", "started_at": started, "finished_at": now(),
                    "child_process_terminated": True,
                    "deadline_seconds": effective_deadline_seconds,
                    "evaluator_stdout_tail": evaluator_stdout,
                    "evaluator_stderr_tail": evaluator_stderr,
                }
                report["summary"] = {
                    "overall_pass": False, "overall_acceptance_pass": False,
                    "completed_case_count": len(report.get("results", [])), "partial_evidence_only": True,
                }
                report["failure"] = "Evaluator exceeded the hard deadline; retained completed-case checkpoints but no final acceptance result."
                report["interpretation"] = "Partial results are not acceptance evidence. Review completed cases, captured output, and interruption point."
            except (json.JSONDecodeError, OSError, TypeError, AttributeError):
                report = {
                    "report_schema_version": "runner-failure-2",
                    "status": "BLOCKED_EVALUATOR_DEADLINE_UNREADABLE_CHECKPOINT",
                    "runner": {
                        "status": "TIMED_OUT", "started_at": started, "finished_at": now(),
                        "deadline_seconds": effective_deadline_seconds,
                        "evaluator_stdout_tail": evaluator_stdout,
                        "evaluator_stderr_tail": evaluator_stderr,
                    },
                    "summary": {"overall_pass": False, "overall_acceptance_pass": False},
                    "failure": "Evaluator timed out and its checkpoint could not be parsed.",
                    "interpretation": "This run is not acceptance evidence. Inspect the partial file and captured output.",
                }
        else:
            report = {
                "report_schema_version": "runner-failure-2",
                "status": "BLOCKED_EVALUATOR_DEADLINE",
                "runner": {
                    "status": "TIMED_OUT", "started_at": started, "finished_at": now(),
                    "deadline_seconds": effective_deadline_seconds,
                    "evaluator_stdout_tail": evaluator_stdout,
                    "evaluator_stderr_tail": evaluator_stderr,
                },
                "summary": {
                    "overall_pass": False, "overall_acceptance_pass": False,
                    "completed_case_count": 0, "partial_evidence_only": True,
                },
                "failure": "Evaluator exceeded the hard deadline before writing its first case checkpoint.",
                "interpretation": "This run is not acceptance evidence. No completed visitor cases were preserved; use captured output to diagnose.",
            }
    try:
        atomic_write_json(output, report)
    except OSError as exc:
        print(
            f"FATAL_REPORT_PUBLICATION_FAILURE: timeout/no-report artifact could not be published: {type(exc).__name__}: {exc}",
            file=sys.stderr,
        )
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
