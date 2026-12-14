"""Fail-closed report admission tests for the bounded live evaluator runner."""
import hashlib
import importlib.util
import json
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "run_bounded_guide_live_evaluation.py"
SPEC = importlib.util.spec_from_file_location("bounded_runner", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

EVALUATOR = Path(__file__).resolve().parents[1] / "scripts" / "guide_candidate_live_evaluation.py"
EVALUATOR_SPEC = importlib.util.spec_from_file_location("candidate_evaluator", EVALUATOR)
EVALUATOR_MODULE = importlib.util.module_from_spec(EVALUATOR_SPEC)
EVALUATOR_SPEC.loader.exec_module(EVALUATOR_MODULE)


def valid_report():
    checks = [{"name": "visitor_answer", "passed": True, "detail": "ok"}]
    results = [
        {"benchmark_id": "gold-1", "split": "gold_standard", "checks": checks, "passed": True},
        {"benchmark_id": "held-1", "split": "held_out", "checks": checks, "passed": True},
    ]
    probe_checks = [{"name": "probe", "passed": True, "detail": "ok"}]
    return {
        "report_schema_version": "1.2.0",
        "status": "EVALUATION_COMPLETED_HUMAN_REVIEW_PENDING",
        "checkpoint_state": "COMPLETED",
        "git_commit": "abc123",
        "runtime_identity": {"deployment_commit_sha": "abc123"},
        "gold_standard_count": 1,
        "heldout_count": 1,
        "results": results,
        "provider_probe": {"provider_probe_checks": probe_checks},
        "summary": {
            "gold_standards_passed": 1, "gold_standards_total": 1,
            "heldout_passed": 1, "heldout_total": 1,
            "failed_gold_standard_ids": [], "failed_heldout_ids": [],
            "overall_pass": True, "overall_acceptance_pass": True,
        },
    }


def test_admits_fresh_completed_consistent_report():
    assert MODULE.validate_completed_report(valid_report(), "abc123") is True


def test_rejects_in_progress_checkpoint():
    report = valid_report()
    report["checkpoint_state"] = "IN_PROGRESS"
    try:
        MODULE.validate_completed_report(report, "abc123")
    except ValueError as exc:
        assert "COMPLETED" in str(exc)
    else:
        raise AssertionError("IN_PROGRESS report must not be admitted")


def test_rejects_missing_result_even_when_summary_claims_pass():
    report = valid_report()
    report["results"].pop()
    try:
        MODULE.validate_completed_report(report, "abc123")
    except ValueError:
        pass
    else:
        raise AssertionError("incomplete result collection must be rejected")


def test_rejects_summary_flag_inconsistent_with_result_checks():
    report = valid_report()
    report["max_gold_standards"] = 6
    report["results"][0]["checks"][0]["passed"] = False
    report["results"][0]["passed"] = False
    try:
        MODULE.validate_completed_report(report, "abc123")
    except ValueError:
        pass
    else:
        raise AssertionError("summary must be independently reconciled")


def test_rejects_duplicate_case_ids():
    report = valid_report()
    report["results"][1]["benchmark_id"] = "gold-1"
    try:
        MODULE.validate_completed_report(report, "abc123")
    except ValueError:
        pass
    else:
        raise AssertionError("duplicate case IDs must be rejected")


def test_rejects_wrong_runtime_commit():
    report = valid_report()
    report["runtime_identity"]["deployment_commit_sha"] = "wrong"
    try:
        MODULE.validate_completed_report(report, "abc123")
    except ValueError:
        pass
    else:
        raise AssertionError("runtime SHA mismatch must be rejected")


def test_rejects_pending_provider_probe_or_incomplete_probe_checks():
    report = valid_report()
    report["provider_probe"]["provider_probe_checks"] = []
    try:
        MODULE.validate_completed_report(report, "abc123")
    except ValueError:
        pass
    else:
        raise AssertionError("empty provider probe check list must be rejected")


def test_rejects_overall_pass_when_any_check_fails():
    report = valid_report()
    report["max_gold_standards"] = MODULE.EVALUATOR_GOLD_STANDARD_LIMIT
    report["results"][0]["checks"][0]["passed"] = False
    report["results"][0]["passed"] = False
    report["summary"]["gold_standards_passed"] = 0
    report["summary"]["failed_gold_standard_ids"] = ["gold-1"]
    report["summary"]["overall_pass"] = True
    report["summary"]["overall_acceptance_pass"] = True
    try:
        MODULE.validate_completed_report(report, "abc123")
    except ValueError:
        pass
    else:
        raise AssertionError("false positive overall pass must be rejected")

def test_rejects_unique_but_wrong_case_ids_against_expected_workload():
    report = valid_report()
    try:
        MODULE.validate_completed_report(report, "abc123", ["gold-1", "required-held-case"])
    except ValueError as exc:
        assert "exact expected evaluation workload" in str(exc)
    else:
        raise AssertionError("semantically substituted case ID must be rejected")


def test_rejects_non_integer_workload_counts_as_structured_validation_error():
    report = valid_report()
    report["heldout_count"] = None
    try:
        MODULE.validate_completed_report(report, "abc123")
    except ValueError as exc:
        assert "integers" in str(exc)
    else:
        raise AssertionError("malformed workload count must be rejected")

def test_runner_marks_automated_pass_as_human_review_pending():
    report = valid_report()
    MODULE.validate_completed_report(report, "abc123")
    # Runner must never interpret evaluator heuristic flags as human acceptance.
    report["summary"]["overall_acceptance_pass"] = False
    assert report["summary"]["overall_pass"] is True
    assert report["summary"]["overall_acceptance_pass"] is False


def test_rejects_case_ids_assigned_to_wrong_evaluation_split():
    report = valid_report()
    try:
        MODULE.validate_completed_report(
            report, "abc123", ["gold-1", "held-1"],
            expected_gold_ids=["held-1"], expected_heldout_ids=["gold-1"],
        )
    except ValueError as exc:
        assert "IDs do not match" in str(exc)
    else:
        raise AssertionError("correct IDs in wrong splits must be rejected")


def test_rejects_duplicate_expected_workload_ids():
    report = valid_report()
    try:
        MODULE.validate_completed_report(report, "abc123", ["gold-1", "gold-1"])
    except ValueError as exc:
        assert "duplicate case IDs" in str(exc)
    else:
        raise AssertionError("duplicate expected workload IDs must be rejected")


def test_rejects_missing_expected_workload_id():
    report = valid_report()
    try:
        MODULE.validate_completed_report(report, "abc123", ["gold-1", None])
    except ValueError as exc:
        assert "missing or invalid" in str(exc)
    else:
        raise AssertionError("missing expected workload IDs must be rejected")


def test_rejects_result_order_that_differs_from_evaluator_workload():
    report = valid_report()
    try:
        MODULE.validate_completed_report(
            report, "abc123", ["gold-1", "held-1"],
            expected_sequence=[("held-1", "held_out"), ("gold-1", "gold_standard")],
        )
    except ValueError as exc:
        assert "prescribed workload order" in str(exc)
    else:
        raise AssertionError("reordered report results must be rejected")


def test_admits_report_with_exact_evaluator_sequence_and_splits():
    report = valid_report()
    assert MODULE.validate_completed_report(
        report, "abc123", ["gold-1", "held-1"],
        expected_gold_ids=["gold-1"], expected_heldout_ids=["held-1"],
        expected_sequence=[("gold-1", "gold_standard"), ("held-1", "held_out")],
    ) is True


def test_rejects_suite_or_registry_source_hash_mismatch():
    report = valid_report()
    report["evaluation_suite_file_sha256"] = "stale-hash"
    try:
        MODULE.validate_source_evidence(report, {
            "evaluation_suite_file_sha256": "current-hash",
        }, {})
    except ValueError as exc:
        assert "source hash" in str(exc)
    else:
        raise AssertionError("source hash drift must be rejected")


def test_rejects_suite_or_registry_source_commit_mismatch():
    report = valid_report()
    report["registry_file_commit"] = "older-commit"
    try:
        MODULE.validate_source_evidence(report, {}, {
            "registry_file_commit": "current-commit",
        })
    except ValueError as exc:
        assert "source commit" in str(exc)
    else:
        raise AssertionError("source commit drift must be rejected")


def test_runner_rejects_deadline_below_minimum_and_uses_single_effective_value():
    source = SCRIPT.read_text(encoding="utf-8")
    assert 'if args.deadline_seconds < 60:' in source
    assert 'parser.error("--deadline-seconds must be at least 60' in source
    assert "effective_deadline_seconds = args.deadline_seconds" in source
    assert "timeout=effective_deadline_seconds" in source
    timeout_block = source.split("except subprocess.TimeoutExpired as exc:", 1)[1]
    assert '"deadline_seconds": effective_deadline_seconds' in timeout_block
    assert '"deadline_seconds": args.deadline_seconds' not in source


def test_runner_pins_gold_standard_limit_in_evaluator_command():
    source = SCRIPT.read_text(encoding="utf-8")
    assert '"--max-gold-standards", str(EVALUATOR_GOLD_STANDARD_LIMIT)' in source
    assert "EVALUATOR_GOLD_STANDARD_LIMIT = 6" in source


def test_runner_rejects_report_selected_workload_limit():
    source = SCRIPT.read_text(encoding="utf-8")
    assert 'if limit != EVALUATOR_GOLD_STANDARD_LIMIT:' in source
    assert "report max_gold_standards does not match runner-pinned evaluator workload limit" in source


def test_timeout_artifact_marks_child_terminated_and_partial_only():
    source = SCRIPT.read_text(encoding="utf-8")
    timeout_block = source.split("except subprocess.TimeoutExpired as exc:", 1)[1]
    assert '"child_process_terminated": True' in timeout_block
    assert '"status": "TIMED_OUT"' in timeout_block
    assert '"overall_pass": False, "overall_acceptance_pass": False' in timeout_block
    assert "partial_evidence_only" in timeout_block
    assert "subprocess.run(" in source
    assert "timeout=max(60, args.deadline_seconds)" in source


def test_runner_removes_stale_atomic_temp_before_start():
    source = SCRIPT.read_text(encoding="utf-8")
    setup = source.split("output = Path(args.output)", 1)[1].split("started = now()", 1)[0]
    assert 'output.unlink(missing_ok=True)' in setup
    assert 'output.with_name(output.name + ".tmp").unlink(missing_ok=True)' in setup


def test_runner_requires_completed_report_on_zero_exit():
    source = SCRIPT.read_text(encoding="utf-8")
    admission = source.split("if completed.returncode == 0:", 1)[1].split("automated_pass =", 1)[0]
    assert 'report.get("checkpoint_state") != "COMPLETED"' in admission
    assert "zero exit code requires a terminal COMPLETED evaluator report" in admission


def test_nonzero_report_distinguishes_completed_failure_from_partial_checkpoint():
    source = SCRIPT.read_text(encoding="utf-8")
    assert '"COMPLETED_DIAGNOSTIC_FAILURE"' in source
    assert '"PARTIAL_CHECKPOINT_ONLY"' in source
    assert '"original_checkpoint_state": original_checkpoint_state' in source
    assert 'report["summary"]["partial_evidence_only"] = True' in source
    assert "Evaluation completed with failing checks; diagnostic results retained." in source
    assert "incomplete checkpoint; retained results are partial evidence only." in source


def test_runner_converts_malformed_json_shapes_into_rejection_artifact():
    source = SCRIPT.read_text(encoding="utf-8")
    assert "TypeError, AttributeError" in source.split("except (json.JSONDecodeError", 1)[1].split(" as exc:", 1)[0]
    assert '"status": "BLOCKED_REPORT_VALIDATION"' in source
    assert '"overall_pass": False, "overall_acceptance_pass": False' in source
    # Nonzero evaluator reports bypass full admission, so malformed roots and
    # summaries must be caught by the runner's bounded rejection path.
    assert 'report["summary"]["partial_evidence_only"] = True' in source


def test_timeout_checkpoint_malformed_shapes_use_unreadable_checkpoint_artifact():
    source = SCRIPT.read_text(encoding="utf-8")
    timeout_block = source.split("except subprocess.TimeoutExpired as exc:", 1)[1]
    assert "except (json.JSONDecodeError, OSError, TypeError, AttributeError):" in timeout_block
    assert '"status": "BLOCKED_EVALUATOR_DEADLINE_UNREADABLE_CHECKPOINT"' in timeout_block
    assert '"overall_pass": False, "overall_acceptance_pass": False' in timeout_block
    assert "Partial results are not acceptance evidence." in timeout_block


def test_atomic_json_publication_replaces_destination_with_complete_json(tmp_path):
    target = tmp_path / "report.json"
    target.write_text("stale report", encoding="utf-8")
    MODULE.atomic_write_json(target, {"status": "fresh", "summary": {"overall_pass": False}})
    assert json.loads(target.read_text(encoding="utf-8")) == {"status": "fresh", "summary": {"overall_pass": False}}
    assert target.read_text(encoding="utf-8").endswith("\n")
    assert not target.with_name(target.name + ".tmp").exists()


def test_atomic_json_publication_cleans_temp_and_preserves_destination_on_replace_error(tmp_path, monkeypatch):
    target = tmp_path / "report.json"
    target.write_text("prior destination", encoding="utf-8")
    original_replace = Path.replace

    def fail_temp_replace(self, destination):
        if self.name == target.name + ".tmp":
            raise OSError("simulated replace failure")
        return original_replace(self, destination)

    monkeypatch.setattr(Path, "replace", fail_temp_replace)
    try:
        MODULE.atomic_write_json(target, {"status": "new"})
    except OSError as exc:
        assert "simulated replace failure" in str(exc)
    else:
        raise AssertionError("publication failure must propagate to caller")
    assert target.read_text(encoding="utf-8") == "prior destination"
    assert not target.with_name(target.name + ".tmp").exists()


def test_runner_explicitly_surfaces_final_report_publication_failure():
    source = SCRIPT.read_text(encoding="utf-8")
    assert "FATAL_REPORT_PUBLICATION_FAILURE:" in source
    assert "return 2" in source[source.index("FATAL_REPORT_PUBLICATION_FAILURE:"):]


def test_runner_handles_publication_failures_for_success_rejection_and_timeout_paths():
    source = SCRIPT.read_text(encoding="utf-8")
    assert "final evaluator report could not be published" in source
    assert "rejection artifact could not be published" in source
    assert "timeout/no-report artifact could not be published" in source
    assert source.count("except OSError") >= 2


def test_runner_fails_closed_when_evaluator_reports_fatal_publication_error():
    source = SCRIPT.read_text(encoding="utf-8")
    fatal_check = source.split("if evaluator_stderr:", 1)[1].split("if output.exists():", 1)[0]
    assert '"FATAL_REPORT_PUBLICATION_FAILURE:" in evaluator_stderr' in fatal_check
    assert "retained checkpoint is diagnostic only" in fatal_check
    assert "return 2" in fatal_check


def test_evaluator_atomic_publication_cleans_temp_file_on_failure():
    source = EVALUATOR.read_text(encoding="utf-8")
    helper = source.split("def atomic_write_json", 1)[1].split("def check(", 1)[0]
    assert "try:" in helper and "temporary.replace(path)" in helper
    assert "temporary.unlink(missing_ok=True)" in helper
    assert "except OSError:" in helper


def test_evaluator_atomic_publication_failure_preserves_prior_report_and_cleans_temp(tmp_path, monkeypatch):
    target = tmp_path / "report.json"
    target.write_text("prior checkpoint", encoding="utf-8")
    original_replace = Path.replace

    def fail_temp_replace(self, destination):
        if self.name == target.name + ".tmp":
            raise OSError("simulated evaluator replace failure")
        return original_replace(self, destination)

    monkeypatch.setattr(Path, "replace", fail_temp_replace)
    try:
        EVALUATOR_MODULE.atomic_write_json(target, {"checkpoint_state": "COMPLETED"})
    except OSError as exc:
        assert "simulated evaluator replace failure" in str(exc)
    else:
        raise AssertionError("evaluator publication failure must propagate")
    assert target.read_text(encoding="utf-8") == "prior checkpoint"
    assert not target.with_name(target.name + ".tmp").exists()


def test_runner_reconciles_nonzero_exit_with_completed_report_claiming_pass(tmp_path, monkeypatch):
    import json
    import subprocess
    import sys

    output = tmp_path / "runner-report.json"
    report = valid_report()
    report["results"][0]["final_acceptance"] = True
    report["results"][0]["checkpoint_only"] = True
    report["status"] = "EVALUATION_COMPLETED_HUMAN_REVIEW_PENDING"

    def fake_run(command, **kwargs):
        output.write_text(json.dumps(report), encoding="utf-8")
        return subprocess.CompletedProcess(command, 3, stdout="", stderr="evaluator failed")

    monkeypatch.setattr(MODULE.subprocess, "run", fake_run)
    monkeypatch.setattr(sys, "argv", ["runner", "--base-url", "https://candidate.invalid", "--output", str(output)])

    exit_code = MODULE.main()
    admitted = json.loads(output.read_text(encoding="utf-8"))

    assert exit_code == 3
    assert admitted["checkpoint_state"] == "COMPLETED"
    assert admitted["runner"]["status"] == "EVALUATOR_FAILED"
    assert admitted["runner"]["automated_evaluation_pass"] is False
    assert admitted["runner"]["evidence_classification"] == "COMPLETED_DIAGNOSTIC_FAILURE"
    assert admitted["summary"]["overall_pass"] is False
    assert admitted["summary"]["overall_acceptance_pass"] is False
    assert admitted["runner"]["acceptance_status"] == "HUMAN_REVIEW_PENDING"
    assert admitted["status"] == "EVALUATOR_COMPLETED_WITH_FAILURE_HUMAN_REVIEW_PENDING"
    assert admitted["results"][0]["final_acceptance"] is False
    assert admitted["results"][0]["checkpoint_only"] is False


def test_runner_reconciles_zero_exit_with_completed_report_claiming_failure(tmp_path, monkeypatch):
    import json
    import subprocess
    import sys

    output = tmp_path / "runner-report.json"
    report = valid_report()
    report["max_gold_standards"] = MODULE.EVALUATOR_GOLD_STANDARD_LIMIT
    report["results"][0]["checks"][0]["passed"] = False
    report["results"][0]["passed"] = False
    report["summary"]["gold_standards_passed"] = 0
    report["summary"]["failed_gold_standard_ids"] = ["gold-1"]
    report["summary"]["overall_pass"] = False
    report["summary"]["overall_acceptance_pass"] = False

    def fake_run(command, **kwargs):
        output.write_text(json.dumps(report), encoding="utf-8")
        return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

    monkeypatch.setattr(MODULE.subprocess, "run", fake_run)
    monkeypatch.setattr(sys, "argv", ["runner", "--base-url", "https://candidate.invalid", "--output", str(output)])
    monkeypatch.setattr(MODULE.subprocess, "check_output", lambda *args, **kwargs: "abc123\n")
    monkeypatch.setattr(MODULE, "validate_source_evidence", lambda *args, **kwargs: True)
    monkeypatch.setattr(MODULE, "validate_completed_report", lambda *args, **kwargs: True)

    # Registry/suite reads and workload construction are kept local and deterministic.
    from unittest.mock import mock_open
    original_open = Path.open
    def fake_open(path, *args, **kwargs):
        if str(path).endswith("guide_learning_evaluation_set.json"):
            return mock_open(read_data=json.dumps({"cases": [{"case_id": "held-1"}]})).return_value
        if str(path).endswith("guide_live_critical_evaluation_cases.json"):
            return mock_open(read_data=json.dumps({"cases": []})).return_value
        if str(path).endswith("gold_standard_registry.json"):
            return mock_open(read_data=json.dumps({"records": [{"subsystem": "general-purpose-guide", "status": "USER_APPROVED_GOLD_STANDARD", "benchmark_id": "gold-1", "query": "q", "expected_response": "a"}]})).return_value
        return original_open(path, *args, **kwargs)
    monkeypatch.setattr(Path, "open", fake_open)
    monkeypatch.setattr(Path, "read_bytes", lambda path: b"fixture-source")

    exit_code = MODULE.main()
    admitted = json.loads(output.read_text(encoding="utf-8"))

    assert exit_code == 0
    assert admitted["runner"]["status"] == "EVALUATOR_FAILED"
    assert admitted["runner"]["automated_evaluation_pass"] is False
    assert admitted["summary"]["overall_pass"] is False
    assert admitted["summary"]["overall_acceptance_pass"] is False
    assert admitted["runner"]["acceptance_status"] == "HUMAN_REVIEW_PENDING"
    assert admitted["status"] == "EVALUATOR_COMPLETED_WITH_FAILURE_HUMAN_REVIEW_PENDING"
    assert admitted["runner"]["automated_evaluation_pass"] is False


def test_timeout_report_discards_stale_success_and_acceptance_claims(tmp_path, monkeypatch):
    import json
    import subprocess
    import sys

    output = tmp_path / "timeout-report.json"
    report = valid_report()
    report["status"] = "EVALUATION_PASSED"
    report["summary"]["overall_pass"] = True
    report["summary"]["overall_acceptance_pass"] = True
    report["summary"]["partial_evidence_only"] = False
    report["runner"] = {"status": "AUTOMATED_EVALUATION_PASS", "automated_evaluation_pass": True}
    report["results"][0]["final_acceptance"] = True

    def timeout_run(command, **kwargs):
        output.write_text(json.dumps(report), encoding="utf-8")
        raise subprocess.TimeoutExpired(command, kwargs.get("timeout", 60), output=b"partial stdout", stderr=b"deadline")

    monkeypatch.setattr(MODULE.subprocess, "run", timeout_run)
    monkeypatch.setattr(sys, "argv", ["runner", "--base-url", "https://candidate.invalid", "--output", str(output)])
    exit_code = MODULE.main()
    admitted = json.loads(output.read_text(encoding="utf-8"))

    assert exit_code == 1
    assert admitted["checkpoint_state"] == "INTERRUPTED_BY_RUNNER_DEADLINE"
    assert admitted["runner"]["status"] == "TIMED_OUT"
    assert admitted["runner"]["child_process_terminated"] is True
    assert admitted["summary"]["overall_pass"] is False
    assert admitted["summary"]["overall_acceptance_pass"] is False
    assert admitted["summary"]["partial_evidence_only"] is True
    assert admitted["status"] == "INTERRUPTED_BY_RUNNER_DEADLINE"
    assert admitted["results"][0]["checkpoint_only"] is True
    assert admitted["results"][0]["final_acceptance"] is False
    assert admitted["runner"].get("automated_evaluation_pass") is None
    assert admitted["runner"].get("acceptance_status") is None


def test_evaluator_checkpoint_marks_case_results_as_non_acceptance_and_terminal_keeps_review_pending():
    source = EVALUATOR.read_text(encoding="utf-8")
    checkpoint = source.split("    def checkpoint():", 1)[1].split("    report={", 1)[0]
    terminal = source.split('    report["checkpoint_state"]="COMPLETED"', 1)[1].split("    out=output_path", 1)[0]
    assert 'report["status"]="IN_PROGRESS"' in checkpoint
    assert 'result["checkpoint_only"]=True' in checkpoint
    assert 'result["final_acceptance"]=False' in checkpoint
    assert 'report["status"]="EVALUATION_COMPLETED_HUMAN_REVIEW_PENDING"' in terminal
    assert 'result["checkpoint_only"]=False' in terminal
    assert 'result["final_acceptance"]=False' in terminal


def test_rejects_completed_report_without_explicit_human_review_pending_status():
    report = valid_report()
    report["status"] = "EVALUATION_PASSED"
    try:
        MODULE.validate_completed_report(report, "abc123")
    except ValueError as exc:
        assert "human review pending" in str(exc)
    else:
        raise AssertionError("legacy pass status must not be admitted as terminal human-review-pending evidence")


def test_terminal_pass_calculation_has_explicit_summary_and_provider_shape_guards():
    source = SCRIPT.read_text(encoding="utf-8")
    pass_block = source.split("summary_for_pass = report.get", 1)[1].split("original_checkpoint_state =", 1)[0]
    assert 'if not isinstance(summary_for_pass, dict):' in pass_block
    assert 'raise ValueError("terminal report summary must be an object before pass calculation")' in pass_block
    assert 'if not isinstance(provider_probe_for_pass, dict):' in pass_block
    assert 'raise ValueError("terminal report provider_probe must be an object before pass calculation")' in pass_block
    assert 'if not isinstance(provider_checks, list) or not provider_checks:' in pass_block
    assert 'raise ValueError("terminal report provider_probe_checks must be a non-empty list before pass calculation")' in pass_block


def test_blocked_admission_artifact_does_not_copy_evaluator_results_or_acceptance_claims():
    source = SCRIPT.read_text(encoding="utf-8")
    rejection = source.split("except (json.JSONDecodeError, OSError, ValueError, TypeError, AttributeError, subprocess.CalledProcessError) as exc:", 1)[1].split("return 1", 1)[0]
    assert '"status": "BLOCKED_REPORT_VALIDATION"' in rejection
    assert '"status": "REPORT_REJECTED"' in rejection
    assert '"summary": {"overall_pass": False, "overall_acceptance_pass": False}' in rejection
    assert '"results":' not in rejection
    assert '"provider_probe":' not in rejection
    assert '"acceptance_status":' not in rejection
    assert '"automated_evaluation_pass":' not in rejection
    assert '"final_acceptance":' not in rejection


def test_timeout_artifact_strips_evaluator_aggregate_provider_and_acceptance_claims():
    source = SCRIPT.read_text(encoding="utf-8")
    timeout_block = source.split("except subprocess.TimeoutExpired as exc:", 1)[1]
    for claim in (
        '"overall_pass", "overall_acceptance_pass", "automated_evaluation_pass"',
        '"acceptance_status", "human_review_status", "final_acceptance"',
        '"accepted", "acceptance", "provider_probe"',
    ):
        assert claim in timeout_block
    assert 'report["checkpoint_state"] = "INTERRUPTED_BY_RUNNER_DEADLINE"' in timeout_block
    assert 'result["checkpoint_only"] = True' in timeout_block
    assert 'result["final_acceptance"] = False' in timeout_block
    assert 'result["passed"] = False' in timeout_block
    assert 'result["evidence_classification"] = "PARTIAL_CHECKPOINT_ONLY"' in timeout_block


def test_timeout_results_cannot_retain_case_pass_claims():
    source = SCRIPT.read_text(encoding="utf-8")
    timeout_block = source.split("except subprocess.TimeoutExpired as exc:", 1)[1]
    assert 'result["passed"] = False' in timeout_block
    assert 'result["evidence_classification"] = "PARTIAL_CHECKPOINT_ONLY"' in timeout_block
    assert 'result["checkpoint_only"] = True' in timeout_block
    assert 'result["final_acceptance"] = False' in timeout_block


def test_workflow_outcome_artifact_keeps_automated_completion_distinct_from_acceptance():
    workflow = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "candidate-live-guide-evaluation.yml"
    source = workflow.read_text(encoding="utf-8")
    outcome = source.split("report = {", 1)[1].split("with open(\"artifacts/candidate-workflow-stage-outcome.json\"", 1)[0]

    assert '"automated_stages_complete":' in outcome
    assert '"overall_status": "AUTOMATED_STAGES_COMPLETE_HUMAN_REVIEW_PENDING"' in outcome
    assert '"human_review_status": "PENDING"' in outcome
    assert '"visitor_acceptance": False' in outcome
    assert '"institutional_acceptance": False' in outcome
    assert '"release_authorization": False' in outcome
    assert "not visitor, institutional, owner, or release acceptance" in outcome
    assert "Human review remains pending" in outcome
    assert '"overall_status": "PASS"' not in outcome
