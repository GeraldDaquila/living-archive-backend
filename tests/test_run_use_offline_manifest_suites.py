import json
import tempfile
import unittest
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


if __name__ == "__main__":
    unittest.main()
