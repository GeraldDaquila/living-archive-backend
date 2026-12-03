#!/usr/bin/env python3
"""Validate blind semantic review package and score locked review sheets.

No provider calls, answer generation, candidate activation, runtime injection,
production effect, or unblinding are performed by this tool.
"""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "docs/qa/stewardship_paternalism_blinded_semantic_review_protocol.json"
SUITE = ROOT / "docs/qa/stewardship_without_paternalism_candidate_eval_cases.json"
SHEET = ROOT / "docs/qa/stewardship_paternalism_blind_review_sheet.template.json"
REPORT = ROOT / "artifacts/qa/stewardship_paternalism_blind_review_validation.json"


def validate():
    protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    suite = json.loads(SUITE.read_text(encoding="utf-8"))
    sheet = json.loads(SHEET.read_text(encoding="utf-8"))
    cases = suite.get("cases", [])
    dimensions = protocol.get("dimensions", [])
    expected_ids = {c["case_id"] for c in cases}
    sheet_ids = {r.get("case_id") for r in sheet.get("reviews", [])}
    checks = {
        "protocol_status_not_captured": protocol.get("status") == "REVIEW_PROTOCOL_ONLY_NOT_CAPTURED",
        "provider_calls_not_authorized": protocol.get("authorization", {}).get("provider_calls_authorized") is False,
        "runtime_and_production_gated": protocol.get("authorization", {}).get("runtime_activation_authorized") is False and protocol.get("authorization", {}).get("production_effect_authorized") is False,
        "seven_scoring_dimensions": len(dimensions) == 7,
        "all_dimensions_have_0_to_3_anchors": all(d.get("scale") == "0-3" and set(d.get("anchors", {})) == {"0", "1", "2", "3"} for d in dimensions),
        "review_sheet_covers_exact_14_cases": len(sheet.get("reviews", [])) == 14 and sheet_ids == expected_ids,
        "review_sheet_blind_labels_only": all(set(r.keys()) == {"case_id", "answer_x", "answer_y", "reviewer_1", "reviewer_2", "adjudication"} for r in sheet.get("reviews", [])),
        "case_ids_unique": len(sheet_ids) == len(sheet.get("reviews", [])),
        "no_answer_text_prefilled": all(not r.get("answer_x") and not r.get("answer_y") for r in sheet.get("reviews", [])),
    }
    report = {
        "status": "PASS" if all(checks.values()) else "FAIL",
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "case_count": len(cases),
        "provider_calls_made": 0,
        "semantic_quality_evaluated": False,
        "unblinding_performed": False,
        "production_effect": False,
        "verdict": "REVIEW_PACKAGE_READINESS_ONLY_NOT_SEMANTIC_EVIDENCE",
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    result = validate()
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["status"] == "PASS" else 1)
