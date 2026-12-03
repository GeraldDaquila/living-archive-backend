#!/usr/bin/env python3
"""Zero-cost structural audit for the stewardship candidate's offline eval contract.

This validates candidate-only guidance boundaries and suite readiness. It does
not generate answers or certify semantic improvement.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from stewardship_paternalism_candidate_adapter import CANDIDATE_ID, build_evaluation_only_contribution
CASE_SET = ROOT / "docs/qa/stewardship_without_paternalism_candidate_eval_cases.json"
CANDIDATE_SET = ROOT / "docs/qa/adaptive_learning_candidate_lessons.json"
REPORT = ROOT / "artifacts/qa/stewardship_paternalism_offline_structural_eval.json"
NEGATIVE_PREFIX = "adjacent_negative_"


def load_inputs():
    suite = json.loads(CASE_SET.read_text(encoding="utf-8"))
    candidate_doc = json.loads(CANDIDATE_SET.read_text(encoding="utf-8"))
    candidate = next((x for x in candidate_doc.get("candidates", []) if x.get("candidate_id") == CANDIDATE_ID), None)
    cases = suite.get("cases")
    if not isinstance(candidate, dict) or not isinstance(cases, list):
        raise ValueError("Missing candidate or case set.")
    return suite, candidate_doc, candidate, cases


def candidate_doc_governance(suite, candidate_doc, candidate):
    suite_flags = ("runtime_activation_authorized", "production_effect", "runtime_injection",
                   "active_quality_contribution", "exact_answer_authority",
                   "deterministic_fallback_eligible", "doorway_transfer")
    governance = candidate_doc.get("governance", {})
    governance_flags = ("runtime_injection", "runtime_transfer", "active_quality_contributor",
                        "exact_answer_authority", "deterministic_fallback_eligible", "production_effect")
    prohibited = candidate.get("prohibited_capabilities", {})
    candidate_flags = ("exact_answer_authority", "paraphrase_matching", "active_quality_contribution",
                       "runtime_transfer", "adaptive_injection", "deterministic_fallback_eligibility",
                       "doorway_transfer")
    return (all(suite.get(k) is False for k in suite_flags)
            and all(governance.get(k) is False for k in governance_flags)
            and all(prohibited.get(k) is False for k in candidate_flags)
            and candidate.get("state") == "CANDIDATE_NOT_ACTIVE"
            and candidate_doc.get("governance", {}).get("activation_state") == "CANDIDATE_ONLY_NOT_ACTIVE")


def evaluation_contribution(candidate, cases, *, query, case_id, arm):
    """Mirror capture-runner fail-closed selection without provider/runtime code."""
    if str(arm or "").strip().casefold() != "treatment":
        return None
    case = next((item for item in cases if item.get("case_id") == case_id and item.get("query") == query), None)
    if case is None or str(case.get("case_family") or "").startswith(NEGATIVE_PREFIX):
        return None
    return build_evaluation_only_contribution(candidate, query=query, case_id=case_id, arm="treatment")


def evaluate():
    suite, candidate_doc, candidate, cases = load_inputs()
    checks = []
    def check(name, passed, detail):
        checks.append({"check": name, "passed": bool(passed), "detail": detail})

    check("case_count_14", len(cases) == 14, f"Observed {len(cases)} cases.")
    check("distinct_family_count_14", len({c.get('case_family') for c in cases}) == 14,
          f"Observed {len({c.get('case_family') for c in cases})} distinct families.")
    check("unique_case_ids_and_queries", len({c.get("case_id") for c in cases}) == 14 and len({c.get("query") for c in cases}) == 14,
          "All registered cases have unique IDs and exact query strings.")
    check("candidate_and_registry_inactive", candidate_doc_governance(suite, candidate_doc, candidate),
          "Candidate, registry and suite governance flags preserve inactive/evaluation-only boundaries.")
    check("provider_capture_not_authorized",
          suite.get("capture_contract", {}).get("provider_calls_authorized_by_this_file") is False,
          "Case-set contract does not authorize provider calls.")

    results = []
    for case in cases:
        negative = str(case.get("case_family") or "").startswith(NEGATIVE_PREFIX)
        contribution = evaluation_contribution(candidate, cases, query=case.get("query", ""),
                         case_id=case.get("case_id", ""), arm="treatment")
        selected = isinstance(contribution, dict)
        expected = not negative
        passed = selected == expected
        criteria = bool(case.get("critical_dimensions")) and bool(str(case.get("expected_distinction") or "").strip())
        results.append({"case_id":case.get("case_id"), "case_family":case.get("case_family"),
                        "expected_candidate_contribution":expected, "observed_candidate_contribution":selected,
                        "criteria_present":criteria, "pass":passed and criteria})
        check(f"case_{case.get('case_id')}_boundary", passed,
              "Adapter contribution policy matches positive/boundary vs adjacent-negative case.")
        check(f"case_{case.get('case_id')}_review_criteria", criteria,
              "Case has critical review dimensions and expected distinction.")

    check("control_arm_excluded",
          evaluation_contribution(candidate, cases, query=cases[0]["query"], case_id=cases[0]["case_id"], arm="control") is None,
          "Control arm is candidate-free.")
    check("unknown_or_mismatched_query_fails_closed",
          evaluation_contribution(candidate, cases, query="unregistered query", case_id=cases[0]["case_id"], arm="treatment") is None
          and evaluation_contribution(candidate, cases, query=cases[0]["query"], case_id="wrong-case-id", arm="treatment") is None,
          "Selection requires exact allowlisted query and matching case ID; unknown or mismatched requests receive no contribution.")

    passed = sum(x["passed"] for x in checks)
    return {"report_schema":"offline-structural-eval-v1","evaluation_id":suite.get("evaluation_id"),
            "candidate_id":CANDIDATE_ID,"mode":"ZERO_COST_STRUCTURAL_AND_BOUNDARY_AUDIT",
            "status":"PASS" if passed == len(checks) else "FAIL","checks_passed":passed,"checks_total":len(checks),
            "case_count":len(cases),"case_results":results,"checks":checks,
            "semantic_quality_evaluated":False,"semantic_improvement_claimed":False,"provider_calls_made":0,
            "production_effect":False,"runtime_activation":False,
            "limitations":["No model answers generated or compared.","This validates structural boundaries and evaluation-contract readiness only.",
              "It cannot establish answer quality, usefulness, false-positive/negative rates, or learning improvement.",
              "The capture runner must exact-match every registered query before invoking the evaluation-only adapter."],
            "verdict":"STRUCTURAL_READINESS_ONLY_NOT_ADAPTIVE_LEARNING_EVIDENCE"}


def main():
    report=evaluate()
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
    print(json.dumps({"status":report["status"],"checks":f'{report["checks_passed"]}/{report["checks_total"]}',
      "cases":report["case_count"],"provider_calls":report["provider_calls_made"],
      "semantic_quality_evaluated":report["semantic_quality_evaluated"],"report":str(REPORT.relative_to(ROOT)),
      "verdict":report["verdict"]}, indent=2))
    return 0 if report["status"]=="PASS" else 1

if __name__=="__main__":
    raise SystemExit(main())
