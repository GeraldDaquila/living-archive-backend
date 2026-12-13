#!/usr/bin/env python3
"""Run the live guide evaluator with a hard deadline and guaranteed failure evidence."""
from __future__ import annotations
import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

def now():
    return datetime.now(timezone.utc).isoformat()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--output", default="artifacts/guide-live-evaluation-report.json")
    parser.add_argument("--deadline-seconds", type=int, default=2100)
    args = parser.parse_args()
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    started = now()
    command = [
        sys.executable, "scripts/guide_candidate_live_evaluation.py",
        "--base-url", args.base_url, "--output", str(output),
    ]
    try:
        completed = subprocess.run(command, timeout=max(60, args.deadline_seconds), check=False)
        if output.exists():
            report = json.loads(output.read_text(encoding="utf-8"))
            report["runner"] = {
                "status": "COMPLETED" if completed.returncode == 0 else "EVALUATOR_FAILED",
                "started_at": started, "finished_at": now(),
                "exit_code": completed.returncode,
            }
            output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            return completed.returncode
        report = {
            "report_schema_version": "runner-failure-1",
            "status": "BLOCKED_NO_EVALUATOR_REPORT",
            "runner": {"status": "NO_REPORT", "started_at": started, "finished_at": now(), "exit_code": completed.returncode},
            "summary": {"overall_pass": False, "overall_acceptance_pass": False},
            "failure": "Evaluator exited without creating its expected report file.",
            "interpretation": "This run is not acceptance evidence. Investigate runner/evaluator failure.",
        }
    except subprocess.TimeoutExpired:
        if output.exists():
            try:
                report = json.loads(output.read_text(encoding="utf-8"))
                report["checkpoint_state"] = "INTERRUPTED_BY_RUNNER_DEADLINE"
                report["runner"] = {"status": "TIMED_OUT", "started_at": started, "finished_at": now(), "deadline_seconds": args.deadline_seconds}
                report["summary"] = {"overall_pass": False, "overall_acceptance_pass": False, "completed_case_count": len(report.get("results", [])), "partial_evidence_only": True}
                report["failure"] = "Evaluator exceeded the hard deadline; retained completed-case checkpoints but no final acceptance result."
                report["interpretation"] = "Partial results are not acceptance evidence. Review completed cases and the interruption point."
            except (json.JSONDecodeError, OSError):
                report = {
                    "report_schema_version": "runner-failure-1",
                    "status": "BLOCKED_EVALUATOR_DEADLINE_UNREADABLE_CHECKPOINT",
                    "runner": {"status": "TIMED_OUT", "started_at": started, "finished_at": now(), "deadline_seconds": args.deadline_seconds},
                    "summary": {"overall_pass": False, "overall_acceptance_pass": False},
                    "failure": "Evaluator timed out and its checkpoint could not be parsed.",
                    "interpretation": "This run is not acceptance evidence. Inspect the partial file manually.",
                }
        else:
            report = {
                "report_schema_version": "runner-failure-1",
                "status": "BLOCKED_EVALUATOR_DEADLINE",
                "runner": {"status": "TIMED_OUT", "started_at": started, "finished_at": now(), "deadline_seconds": args.deadline_seconds},
                "summary": {"overall_pass": False, "overall_acceptance_pass": False, "completed_case_count": 0, "partial_evidence_only": True},
                "failure": "Evaluator exceeded the hard deadline before writing its first case checkpoint.",
                "interpretation": "This run is not acceptance evidence. No completed visitor cases were preserved.",
            }
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1

if __name__ == "__main__":
    raise SystemExit(main())
