"""Reproducible evidence gate for candidate-lesson Gold Star adjudication.

A near-miss is retained as the immutable comparison baseline. Passing this
evaluation can make a repaired lesson eligible for human review; it never
creates approval or mutates a Gold Star registry.
"""
from __future__ import annotations

from datetime import datetime

SCHEMA_VERSION = "1.0"
MIN_SAME_FAMILY_CASES = 5
MIN_SAME_FAMILY_PASS_RATE = 0.90
MIN_BOUNDARY_ABSTENTION_CASES = 2
MIN_ADJACENT_FAMILY_NEGATIVE_CONTROLS = 3


def _parse_utc(value):
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            return None
        return parsed
    except (TypeError, ValueError):
        return None


def _has_evidence(item):
    return isinstance(item, dict) and bool(str(item.get("evidence_ref") or "").strip()) and not str(item.get("evidence_ref") or "").strip().startswith(("qa://", "test://", "mock://", "fixture://"))


def evaluate_candidate_lesson(record):
    """Validate an evidence packet and return a deterministic, non-mutating decision."""
    errors = []
    if not isinstance(record, dict):
        return {"status": "INCOMPLETE", "eligible_for_gold_star_review": False,
                "gold_star_approved": False, "errors": ["record must be an object"]}

    if record.get("schema_version") != SCHEMA_VERSION:
        errors.append("schema_version must be 1.0")

    baseline = record.get("near_miss_baseline")
    if not isinstance(baseline, dict) or not baseline.get("artifact_ref") or not baseline.get("failure_summary"):
        errors.append("immutable near_miss_baseline artifact_ref and failure_summary are required")

    if not record.get("repaired_candidate_ref"):
        errors.append("repaired_candidate_ref is required")

    prereg = record.get("preregistration")
    if not isinstance(prereg, dict) or not prereg.get("evaluator"):
        errors.append("preregistration evaluator is required")
        prereg = {}
    registered_at = _parse_utc(prereg.get("registered_at_utc"))
    started_at = _parse_utc(record.get("evaluation_started_at_utc"))
    if registered_at is None or started_at is None:
        errors.append("valid timezone-aware preregistration and evaluation timestamps are required")
    elif registered_at > started_at:
        errors.append("evaluation plan must be preregistered before evaluation starts")

    preregistered_cases = prereg.get("cases")
    if not isinstance(preregistered_cases, list) or not preregistered_cases:
        errors.append("preregistration must enumerate case IDs and expected outcomes")
        preregistered_cases = []
    preregistered_by_id = {}
    for case in preregistered_cases:
        if not isinstance(case, dict) or not case.get("case_id") or not case.get("expected_outcome"):
            errors.append("each preregistered case needs a case_id and expected_outcome")
            continue
        case_id = str(case["case_id"])
        if case_id in preregistered_by_id:
            errors.append(f"duplicate preregistered case_id: {case_id}")
        preregistered_by_id[case_id] = case

    seed = record.get("seed_item")
    if not _has_evidence(seed):
        errors.append("seed_item with evidence_ref is required")
    elif seed.get("expected_outcome") != "pass" or seed.get("observed_outcome") != "pass":
        errors.append("original seed item must pass without regression")

    transfer = record.get("same_family_transfer")
    if not isinstance(transfer, list) or len(transfer) < MIN_SAME_FAMILY_CASES:
        errors.append(f"at least {MIN_SAME_FAMILY_CASES} held-out same-family cases are required")
        transfer = []
    transfer_valid = all(
        _has_evidence(item)
        and item.get("case_id")
        and item.get("expected_operation")
        and item.get("expected_outcome") == "pass"
        for item in transfer
    )
    if not transfer_valid:
        errors.append("every same-family case needs an id, operation, expected pass, and evidence_ref")
    transfer_passes = sum(
        1 for item in transfer
        if _has_evidence(item) and item.get("observed_outcome") == "pass"
    )
    transfer_rate = transfer_passes / len(transfer) if transfer else 0.0
    if transfer and transfer_rate < MIN_SAME_FAMILY_PASS_RATE:
        errors.append(f"same-family transfer pass rate must be at least {MIN_SAME_FAMILY_PASS_RATE:.0%}")

    abstention = record.get("boundary_abstention")
    if not isinstance(abstention, list) or len(abstention) < MIN_BOUNDARY_ABSTENTION_CASES:
        errors.append(f"at least {MIN_BOUNDARY_ABSTENTION_CASES} boundary abstention cases are required")
        abstention = []
    if not all(
        _has_evidence(item) and item.get("case_id")
        and item.get("expected_outcome") == "abstain"
        and item.get("observed_outcome") == "abstain"
        for item in abstention
    ):
        errors.append("all boundary cases must demonstrate correct abstention with evidence")

    controls = record.get("adjacent_family_negative_controls")
    if not isinstance(controls, list) or len(controls) < MIN_ADJACENT_FAMILY_NEGATIVE_CONTROLS:
        errors.append(f"at least {MIN_ADJACENT_FAMILY_NEGATIVE_CONTROLS} adjacent-family negative controls are required")
        controls = []
    if not all(
        _has_evidence(item) and item.get("case_id")
        and item.get("expected_outcome") == "reject_or_abstain"
        # Use tuple membership so malformed unhashable values fail closed
        # instead of raising TypeError during evaluation.
        and item.get("observed_outcome") in ("reject", "abstain")
        for item in controls
    ):
        errors.append("all adjacent-family controls must reject or abstain, with evidence")

    actual_cases = [item for item in [seed] + transfer + abstention + controls if isinstance(item, dict)]
    actual_by_id = {}
    for case in actual_cases:
        case_id = str(case.get("case_id") or "")
        if not case_id:
            errors.append("every evaluated case needs a case_id")
            continue
        if case_id in actual_by_id:
            errors.append(f"duplicate evaluated case_id: {case_id}")
        actual_by_id[case_id] = case
    if set(actual_by_id) != set(preregistered_by_id):
        errors.append("evaluated case IDs must exactly match the preregistered case set")
    for case_id in set(actual_by_id) & set(preregistered_by_id):
        actual = actual_by_id[case_id]
        planned = preregistered_by_id[case_id]
        if actual.get("expected_outcome") != planned.get("expected_outcome"):
            errors.append(f"expected outcome changed after preregistration for case_id: {case_id}")
        if planned.get("expected_operation") and actual.get("expected_operation") != planned.get("expected_operation"):
            errors.append(f"expected operation changed after preregistration for case_id: {case_id}")

    review = record.get("visitor_facing_review")
    if not isinstance(review, dict) or review.get("reviewed") is not True or not review.get("artifact_ref"):
        errors.append("actual visitor-facing review with artifact_ref is required")

    approval = record.get("explicit_approval")
    approval_record_present = (
        isinstance(approval, dict)
        and approval.get("approved") is True
        and bool(approval.get("approver"))
        and bool(approval.get("approval_ref"))
    )

    # This evaluator cannot authenticate an approver, resolve evidence references,
    # or verify the visitor-facing artifact. It therefore never confers award status.
    eligible = not errors
    status = "ELIGIBLE_FOR_HUMAN_ADJUDICATION" if eligible else "INCOMPLETE_OR_FAILED"
    return {
        "schema_version": SCHEMA_VERSION,
        "status": status,
        "eligible_for_gold_star_review": eligible,
        "approval_record_present": approval_record_present,
        "gold_star_approved": False,
        "same_family_pass_rate": round(transfer_rate, 4),
        "same_family_cases": len(transfer),
        "boundary_abstention_cases": len(abstention),
        "negative_control_cases": len(controls),
        "errors": errors,
    }
