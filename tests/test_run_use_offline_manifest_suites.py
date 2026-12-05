import json
import tempfile
import unittest
from unittest.mock import patch
import subprocess
from pathlib import Path

from scripts.run_use_offline_manifest_suites import run_manifest

SHA = "c26915ca82f92a6fdb7ad89edbec593f81677820"


def manifest(command):
    return {
        "schema_version": "1.0.0",
        "rules": {"fail_closed": True},
        "suites": [{
            "id": "mini-suite",
            "domain": "runner unit test",
            "source_workflow": "unit-test",
            "scope": "local",
            "evidence": "test report",
            "commands": [command],
            "mandatory_for_full_offline_suite": True,
            "timeout_minutes": 1,
            "status": "test-only",
        }],
    }


class ManifestRunnerTests(unittest.TestCase):
    def run_case(self, command):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest_path = root / "manifest.json"
            output_path = root / "report.json"
            manifest_path.write_text(json.dumps(manifest(command)), encoding="utf-8")
            report = run_manifest(manifest_path, SHA, output_path)
            saved = json.loads(output_path.read_text(encoding="utf-8"))
            return report, saved

    def test_success_records_candidate_and_run_bound_result(self):
        report, saved = self.run_case("python -c 'print(123)'")
        self.assertEqual(report["overall_status"], "PASS")
        record = saved["results"]["mini-suite"]
        self.assertEqual(record["status"], "PASS")
        self.assertEqual(record["candidate_sha"], SHA)
        self.assertTrue(record["run_id"])
        self.assertTrue(record["completed_at"])
        self.assertEqual(record["commands"][0]["exit_code"], 0)

    def test_failure_is_fail_closed_and_recorded(self):
        report, saved = self.run_case("python -c 'raise SystemExit(7)'")
        self.assertEqual(report["overall_status"], "FAIL_CLOSED")
        record = saved["results"]["mini-suite"]
        self.assertEqual(record["status"], "FAIL")
        self.assertEqual(record["commands"][0]["exit_code"], 7)

    def test_invalid_candidate_sha_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "manifest.json"
            path.write_text(json.dumps(manifest("true")), encoding="utf-8")
            with self.assertRaises(ValueError):
                run_manifest(path, "not-a-sha", Path(tmp) / "out.json")

    def test_report_is_checked_against_manifest_envelope(self):
        from scripts.validate_use_offline_suite_manifest import validate_evidence
        report, _saved = self.run_case("true")
        self.assertEqual(validate_evidence(manifest("true"), report, SHA, scope="full_offline_suite"), [])

    def test_missing_mandatory_result_is_rejected(self):
        from scripts.validate_use_offline_suite_manifest import validate_evidence
        report, _saved = self.run_case("true")
        report["results"].pop("mini-suite")
        errors = validate_evidence(manifest("true"), report, SHA, scope="full_offline_suite")
        self.assertTrue(any("missing evidence record" in error for error in errors))

    def test_stale_candidate_sha_is_rejected(self):
        from scripts.validate_use_offline_suite_manifest import validate_evidence
        report, _saved = self.run_case("true")
        errors = validate_evidence(manifest("true"), report, "a" * 40, scope="full_offline_suite")
        self.assertTrue(any("candidate_sha" in error for error in errors))

    def test_missing_run_id_is_rejected(self):
        from scripts.validate_use_offline_suite_manifest import validate_evidence
        report, _saved = self.run_case("true")
        report["results"]["mini-suite"]["run_id"] = ""
        errors = validate_evidence(manifest("true"), report, SHA, scope="full_offline_suite")
        self.assertTrue(any("run_id missing or invalid" in error for error in errors))

    def test_missing_completion_timestamp_is_rejected(self):
        from scripts.validate_use_offline_suite_manifest import validate_evidence
        report, _saved = self.run_case("true")
        report["results"]["mini-suite"].pop("completed_at")
        errors = validate_evidence(manifest("true"), report, SHA, scope="full_offline_suite")
        self.assertTrue(any("completed_at missing" in error for error in errors))

    def test_timeout_is_fail_closed_and_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "manifest.json"
            path.write_text(json.dumps(manifest("sleep 999")), encoding="utf-8")
            process = unittest.mock.Mock()
            process.pid = 123
            process.returncode = -9
            process.communicate.side_effect = [
                subprocess.TimeoutExpired("bash", 60, output="partial"),
                ("partial", ""),
            ]
            with patch("scripts.run_use_offline_manifest_suites.subprocess.Popen", return_value=process), \
                 patch("scripts.run_use_offline_manifest_suites.os.killpg") as killpg:
                report = run_manifest(path, SHA, root / "report.json")
                killpg.assert_called_once_with(123, __import__("signal").SIGKILL)
            self.assertEqual(report["overall_status"], "FAIL_CLOSED")
            record = report["results"]["mini-suite"]
            self.assertEqual(record["status"], "TIMEOUT")
            self.assertEqual(record["commands"][0]["status"], "TIMEOUT")

    def test_suite_timeout_is_shared_across_commands(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "manifest.json"
            data = manifest("true")
            data["suites"][0]["commands"] = ["first", "second"]
            path.write_text(json.dumps(data), encoding="utf-8")
            completed = subprocess.CompletedProcess(args="first", returncode=0, stdout="ok", stderr="")
            with patch("scripts.run_use_offline_manifest_suites.time.monotonic", side_effect=[0, 59, 61]), \
                 patch("scripts.run_use_offline_manifest_suites.subprocess.Popen") as popen:
                process = popen.return_value
                process.communicate.return_value = ("ok", "")
                process.returncode = 0
                report = run_manifest(path, SHA, root / "report.json")
            record = report["results"]["mini-suite"]
            self.assertEqual(report["overall_status"], "FAIL_CLOSED")
            self.assertEqual(record["status"], "TIMEOUT")
            self.assertEqual(len(record["commands"]), 2)
            self.assertEqual(record["commands"][0]["status"], "PASS")
            self.assertEqual(record["commands"][1]["status"], "TIMEOUT")
            popen.assert_called_once()

    def test_runner_stops_suite_after_first_failed_command(self):
        command = "false"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "manifest.json"
            data = manifest(command)
            data["suites"][0]["commands"] = ["false", "true"]
            path.write_text(json.dumps(data), encoding="utf-8")
            report = run_manifest(path, SHA, root / "report.json")
            record = report["results"]["mini-suite"]
            self.assertEqual(record["status"], "FAIL")
            self.assertEqual(len(record["commands"]), 1)


if __name__ == "__main__":
    unittest.main()
