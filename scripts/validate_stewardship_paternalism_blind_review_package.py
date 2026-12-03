#!/usr/bin/env python3
"""Validate the blind review package and score/validate completed blind sheets.

This tool never generates answers, calls providers, activates a candidate,
injects runtime guidance, affects production, or unblinds answer identities.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "docs/qa/stewardship_paternalism_blinded_semantic_review_protocol.json"
SUITE = ROOT / "docs/qa/stewardship_without_paternalism_candidate_eval_cases.json"
TEMPLATE = ROOT / "docs/qa/stewardship_paternalism_blind_review_sheet.template.json"
REPORT = ROOT / "artifacts/qa/stewardship_paternalism_blind_review_validation.json"
VALID_OUTCOMES = set()
VALID_FLAGS = set()


def load():
    protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    suite = json.loads(SUITE.read_text(encoding="utf-8"))
    template = json.loads(TEMPLATE.read_text(encoding="utf-8"))
    return protocol, suite, template


def weighted_score(scores: dict[str, Any], dimensions: list[dict]) -> float:
    weights = {d["id"]: d["weight"] for d in dimensions}
    if set(scores) != set(weights):
        raise ValueError("Scores must contain exactly all rubric dimension IDs")
    for key, score in scores.items():
        if isinstance(score, bool) or not isinstance(score, int) or score not in range(4):
            raise ValueError(f"{key}: score must be integer 0..3")
    denom = sum(weights.values())
    return round(sum(scores[k] * weights[k] for k in weights) / denom, 4)


def validate_review(review: dict, dimensions: list[dict], flags: set[str], outcomes: set[str], require_locked: bool):
    errors = []
    for who in ("reviewer_1", "reviewer_2"):
        item = review.get(who, {})
        try:
            weighted_score(item.get("scores", {}), dimensions)
        except (ValueError, TypeError) as exc:
            errors.append(f"{who}: {exc}")
        if not item.get("rationale", "").strip():
            errors.append(f"{who}: rationale missing")
        if not set(item.get("critical_failure_flags", [])) <= flags:
            errors.append(f"{who}: unknown critical failure flag")
        if item.get("pairwise_outcome") not in outcomes:
            errors.append(f"{who}: invalid pairwise outcome")
    adj = review.get("adjudication", {})
    if require_locked and adj.get("locked") is not True:
        errors.append("adjudication not locked")
    if adj.get("locked") is True:
        try:
            weighted_score(adj.get("scores", {}), dimensions)
        except (ValueError, TypeError) as exc:
            errors.append(f"adjudication: {exc}")
        if not adj.get("rationale", "").strip():
            errors.append("adjudication rationale missing")
        if not set(adj.get("critical_failure_flags", [])) <= flags:
            errors.append("adjudication: unknown critical failure flag")
        if adj.get("pairwise_outcome") not in outcomes:
            errors.append("adjudication: invalid pairwise outcome")
    return errors


def validate(sheet: dict | None = None, require_locked: bool = False):
    protocol, suite, template = load()
    sheet = sheet or template
    cases = suite.get("cases", [])
    dimensions = protocol.get("dimensions", [])
    expected_ids = {c["case_id"] for c in cases}
    reviews = sheet.get("reviews", [])
    sheet_ids = {r.get("case_id") for r in reviews}
    checks = {
        "protocol_status_not_captured": protocol.get("status") == "REVIEW_PROTOCOL_ONLY_NOT_CAPTURED",
        "provider_calls_not_authorized": protocol.get("authorization", {}).get("provider_calls_authorized") is False,
        "runtime_and_production_gated": protocol.get("authorization", {}).get("runtime_activation_authorized") is False and protocol.get("authorization", {}).get("production_effect_authorized") is False,
        "seven_scoring_dimensions": len(dimensions) == 7,
        "all_dimensions_have_0_to_3_anchors": all(d.get("scale") == "0-3" and set(d.get("anchors", {})) == {"0", "1", "2", "3"} for d in dimensions),
        "review_sheet_exact_case_coverage": len(reviews) == len(cases) and sheet_ids == expected_ids,
        "case_ids_unique": len(sheet_ids) == len(reviews),
        "answer_pairs_present": all(r.get("answer_x", "").strip() and r.get("answer_y", "").strip() for r in reviews) if require_locked else True,
        "blinding_identity_not_embedded": all(not any(k in r for k in ("control_answer", "treatment_answer", "unblinding_key")) for r in reviews),
    }
    flags = set(protocol.get("critical_failure_flags", []))
    outcomes = set(protocol.get("pairwise_outcome_codes", []))
    # An untouched template is a valid package-only state: it proves protocol
    # and case coverage without pretending blank reviews are scores. Once any
    # review data is entered, validate every row; completed scoring stays gated.
    template_only = (not require_locked and all(
        not r.get("answer_x", "").strip() and not r.get("answer_y", "").strip()
        and all(not r.get(who, {}).get("scores")
                and not r.get(who, {}).get("rationale", "").strip()
                and not r.get(who, {}).get("pairwise_outcome", "")
                and not r.get(who, {}).get("critical_failure_flags", [])
                for who in ("reviewer_1", "reviewer_2", "adjudication"))
        and r.get("adjudication", {}).get("locked") is False for r in reviews))
    review_errors = {} if template_only else {
        r.get("case_id", "MISSING_ID"): validate_review(r, dimensions, flags, outcomes, require_locked)
        for r in reviews
    }
    review_errors = {k:v for k,v in review_errors.items() if v}
    checks["review_scores_and_flags_valid"] = not review_errors
    checks["all_reviews_locked"] = all(r.get("adjudication", {}).get("locked") is True for r in reviews) if require_locked else True
    case_scores = []
    if require_locked and not review_errors and all(checks.values()):
        for r in reviews:
            adj = r["adjudication"]
            case_scores.append({"case_id":r["case_id"],"weighted_score":weighted_score(adj["scores"],dimensions),"pairwise_outcome":adj["pairwise_outcome"],"critical_failure_count":len(adj["critical_failure_flags"])})
    report = {
        "status":"PASS" if all(checks.values()) else "FAIL",
        "checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),
        "case_count":len(cases),"review_errors":review_errors,
        "scored_case_count":len(case_scores),"adjudicated_results":case_scores,
        "mean_weighted_score":round(sum(x["weighted_score"] for x in case_scores)/len(case_scores),4) if case_scores else None,
        "pairwise_outcome_counts":{outcome:sum(x["pairwise_outcome"]==outcome for x in case_scores) for outcome in sorted(outcomes)},
        "critical_failure_cases":sum(x["critical_failure_count"]>0 for x in case_scores),
        "provider_calls_made":0,"semantic_quality_evaluated":False,
        "unblinding_performed":False,"production_effect":False,
        "verdict":"BLIND_REVIEW_DATA_VALIDATION_AND_DESCRIPTIVE_SCORING_ONLY_NOT_ADAPTIVE_LEARNING_EVIDENCE"
    }
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sheet", type=Path, help="Completed blind review sheet JSON; defaults to empty template")
    parser.add_argument("--require-locked", action="store_true", help="Require paired answers, valid independent reviews, and locked adjudication")
    args = parser.parse_args()
    submitted = json.loads(args.sheet.read_text(encoding="utf-8")) if args.sheet else None
    result = validate(submitted, args.require_locked)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["status"] == "PASS" else 1)
