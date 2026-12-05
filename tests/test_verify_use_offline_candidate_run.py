import json
import subprocess
import unittest
from unittest.mock import patch

from scripts.verify_use_offline_candidate_run import (
    QA_JOB_STEPS, REQUIRED_JOB, REQUIRED_STEPS, WORKFLOW_NAME, verify_run,
)

SHA = "6801ceda1eeba81b105c55864259998b1da2bb6a"


HEAD_BRANCH = "fix/attest-full-suite-evidence"
BASE_BRANCH = "engineering/github-use-release-control-foundation"

def successful_run():
    return {
        "databaseId": 12345,
        "name": WORKFLOW_NAME,
        "workflowName": WORKFLOW_NAME,
        "event": "pull_request",
        "status": "completed",
        "conclusion": "success",
        "headSha": SHA,
        "headBranch": HEAD_BRANCH,
        "pullRequests": [{
            "number": 2601,
            "baseRefName": BASE_BRANCH,
            "headRefName": HEAD_BRANCH,
        }],
        "jobs": [{
            "name": REQUIRED_JOB,
            "status": "completed",
            "conclusion": "success",
            "steps": [{"name": name, "status": "completed", "conclusion": "success"}
                      for name in QA_JOB_STEPS],
        }, {
            "name": "Attest validated report (no candidate code)",
            "status": "completed",
            "conclusion": "success",
            "steps": [{"name": name, "status": "completed", "conclusion": "success"} for name in (
                "Download candidate evidence artifact only",
                "Validate reports and manifest as data only",
                "Attest candidate evidence and manifest with GitHub provenance",
            )],
        }],
    }


class CandidateRunEvidenceTests(unittest.TestCase):
    def invoke(self, payload):
        proc = subprocess.CompletedProcess(
            args=["gh"], returncode=0, stdout=json.dumps(payload), stderr=""
        )
        with patch("scripts.verify_use_offline_candidate_run.subprocess.run",
                   return_value=proc):
            return verify_run(
                12345, SHA, expected_head_branch=HEAD_BRANCH,
                expected_pr_number=2601, expected_base_branch=BASE_BRANCH,
            )

    def test_exact_successful_run_and_required_steps_pass(self):
        result = self.invoke(successful_run())
        self.assertTrue(result["verified"])
        self.assertEqual(result["status"], "GITHUB_ACTIONS_RUN_AND_JOB_EVIDENCE_VERIFIED")

    def test_missing_mandatory_manifest_execution_step_fails(self):
        payload = successful_run()
        payload["jobs"][0]["steps"] = [
            step for step in payload["jobs"][0]["steps"]
            if step["name"] != "Execute mandatory full-offline manifest suites"
        ]
        result = self.invoke(payload)
        self.assertFalse(result["verified"])
        self.assertIn("Execute mandatory full-offline manifest suites", result["failed_or_missing_steps"])

    def test_boolean_run_id_is_not_accepted_as_integer_identity(self):
        payload = successful_run()
        payload["databaseId"] = True
        result = self.invoke(payload)
        self.assertFalse(result["verified"])
        self.assertFalse(result["checks"]["run_id_matches"])

    def test_wrong_run_id_fails(self):
        payload = successful_run()
        payload["databaseId"] = 999
        self.assertFalse(self.invoke(payload)["verified"])

    def test_wrong_sha_fails(self):
        payload = successful_run()
        payload["headSha"] = "a" * 40
        self.assertFalse(self.invoke(payload)["verified"])

    def test_wrong_workflow_fails(self):
        payload = successful_run()
        payload["workflowName"] = "untrusted workflow"
        self.assertFalse(self.invoke(payload)["verified"])

    def test_wrong_event_fails(self):
        payload = successful_run()
        payload["event"] = "workflow_dispatch"
        self.assertFalse(self.invoke(payload)["verified"])

    def test_failed_job_fails(self):
        payload = successful_run()
        payload["jobs"][0]["conclusion"] = "failure"
        self.assertFalse(self.invoke(payload)["verified"])

    def test_missing_or_failed_required_step_fails(self):
        payload = successful_run()
        payload["jobs"][0]["steps"][0]["conclusion"] = "failure"
        self.assertFalse(self.invoke(payload)["verified"])
        payload = successful_run()
        payload["jobs"][0]["steps"].pop()
        self.assertFalse(self.invoke(payload)["verified"])

    def test_wrong_branch_fails(self):
        payload = successful_run()
        payload["headBranch"] = BASE_BRANCH
        self.assertFalse(self.invoke(payload)["verified"])

    def test_invalid_inputs_fail_before_query(self):
        self.assertFalse(verify_run(0, SHA)["verified"])
        self.assertFalse(verify_run(123, "bad-sha")["verified"])

    def test_query_failure_fails_closed(self):
        proc = subprocess.CompletedProcess(args=["gh"], returncode=1,
                                          stdout="", stderr="run not found")
        with patch("scripts.verify_use_offline_candidate_run.subprocess.run",
                   return_value=proc):
            result = verify_run(
                12345, SHA, expected_head_branch=HEAD_BRANCH,
                expected_pr_number=2601, expected_base_branch=BASE_BRANCH,
            )
        self.assertFalse(result["verified"])
        self.assertEqual(result["reason"], "github_run_query_failed")

    def test_skipped_required_step_fails_closed(self):
        payload = successful_run()
        payload["jobs"][0]["steps"][3]["conclusion"] = "skipped"
        result = self.invoke(payload)
        self.assertFalse(result["verified"])
        self.assertIn(REQUIRED_STEPS[3], result["failed_or_missing_steps"])

    def test_missing_required_job_fails_closed(self):
        payload = successful_run()
        payload["jobs"] = []
        result = self.invoke(payload)
        self.assertFalse(result["verified"])
        self.assertFalse(result["checks"]["required_job_present"])

    def test_wrong_named_job_fails_closed(self):
        payload = successful_run()
        payload["jobs"][0]["name"] = "another job"
        result = self.invoke(payload)
        self.assertFalse(result["verified"])
        self.assertFalse(result["checks"]["required_job_present"])

    def test_in_progress_run_fails_closed(self):
        payload = successful_run()
        payload["status"] = "in_progress"
        result = self.invoke(payload)
        self.assertFalse(result["verified"])
        self.assertFalse(result["checks"]["run_completed"])
 
    def test_unexpected_candidate_job_step_fails_exact_inventory(self):
        payload = successful_run()
        payload["jobs"][0]["steps"].append({
            "name": "Unexpected network upload",
            "status": "completed",
            "conclusion": "success",
        })
        result = self.invoke(payload)
        self.assertFalse(result["verified"])
        self.assertFalse(result["checks"]["qa_step_inventory_exact"])

    def test_unexpected_or_skipped_extra_job_fails_inventory_check(self):
        payload = successful_run()
        payload["jobs"].append({
            "name": "Unexpected auxiliary job",
            "status": "completed",
            "conclusion": "skipped",
            "steps": [],
        })
        result = self.invoke(payload)
        self.assertFalse(result["verified"])
        self.assertFalse(result["checks"]["expected_job_inventory_exact"])

    def test_missing_separate_attestation_job_fails(self):
        payload = successful_run()
        payload["jobs"] = payload["jobs"][:1]
        result = self.invoke(payload)
        self.assertFalse(result["verified"])
        self.assertFalse(result["checks"]["attestation_job_present"])

    def test_unexpected_attestation_job_step_fails_exact_inventory(self):
        payload = successful_run()
        payload["jobs"][1]["steps"].append({
            "name": "Unexpected artifact mutation",
            "status": "completed",
            "conclusion": "success",
        })
        result = self.invoke(payload)
        self.assertFalse(result["verified"])
        self.assertFalse(result["checks"]["attestation_step_inventory_exact"])

    def test_failed_attestation_step_fails(self):
        payload = successful_run()
        payload["jobs"][1]["steps"][2]["conclusion"] = "failure"
        result = self.invoke(payload)
        self.assertFalse(result["verified"])
        self.assertIn("Attest candidate evidence and manifest with GitHub provenance", result["failed_or_missing_attestation_steps"])

    def test_attestation_step_is_not_expected_in_candidate_job(self):
        payload = successful_run()
        candidate_steps = payload["jobs"][0]["steps"]
        self.assertNotIn("Attest candidate evidence reports with GitHub provenance", [s["name"] for s in candidate_steps])
        self.assertTrue(self.invoke(payload)["verified"])

 

class AdditionalCandidateRunEvidenceTests(CandidateRunEvidenceTests):
    def test_distinct_pr_head_and_base_branches_are_validated_against_head(self):
        payload = successful_run()
        self.assertNotEqual(payload["headBranch"], BASE_BRANCH)
        self.assertTrue(self.invoke(payload)["verified"])

    def test_duplicate_required_jobs_fail_closed(self):
        payload = successful_run()
        payload["jobs"].append(dict(payload["jobs"][0]))
        result = self.invoke(payload)
        self.assertFalse(result["verified"])
        self.assertFalse(result["checks"]["required_job_unique"])


    def test_boolean_pull_request_number_is_not_accepted_as_integer_identity(self):
        payload = successful_run()
        payload["pullRequests"][0]["number"] = True
        result = self.invoke(payload)
        self.assertFalse(result["verified"])
        self.assertFalse(result["checks"]["expected_pr_identity_valid"])

    def test_wrong_pull_request_number_fails(self):
        payload = successful_run()
        payload["pullRequests"][0]["number"] = 2602
        result = self.invoke(payload)
        self.assertFalse(result["verified"])
        self.assertFalse(result["checks"]["expected_pr_identity_valid"])

    def test_wrong_base_branch_fails(self):
        payload = successful_run()
        payload["pullRequests"][0]["baseRefName"] = "main"
        result = self.invoke(payload)
        self.assertFalse(result["verified"])

    def test_run_candidate_sha_is_checked_independently_of_pr_association(self):
        payload = successful_run()
        payload["headSha"] = "b" * 40
        result = self.invoke(payload)
        self.assertFalse(result["verified"])
        self.assertFalse(result["checks"]["candidate_sha_matches"])

    def test_missing_pull_request_association_fails_closed(self):
        payload = successful_run()
        payload.pop("pullRequests")
        self.assertFalse(self.invoke(payload)["verified"])

    def test_duplicate_pull_request_association_fails_closed(self):
        payload = successful_run()
        payload["pullRequests"].append(dict(payload["pullRequests"][0]))
        result = self.invoke(payload)
        self.assertFalse(result["verified"])
        self.assertFalse(result["checks"]["pull_request_identity_unique"])

    def test_duplicate_required_step_names_fail_closed(self):
        payload = successful_run()
        payload["jobs"][0]["steps"].append(dict(payload["jobs"][0]["steps"][0]))
        result = self.invoke(payload)
        self.assertFalse(result["verified"])
        self.assertFalse(result["checks"]["required_steps_unique"])

if __name__ == "__main__":
    unittest.main()
