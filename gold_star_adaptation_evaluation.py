"""Governed paired evaluation for Gold Star structural adaptation.

Uses the canonical Guide learning-evaluation rubric. This module is offline and
non-mutating: it does not collect visitor content, select lessons at runtime, or
promote registry records. Passing evidence means it is ready for human promotion
review, not that a lesson is automatically approved.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime
from math import ceil, sqrt
from statistics import stdev
from typing import Any

VERSION = "1.1"
SCORE_DIMENSIONS = (
    "answer_directness",
    "factual_accuracy",
    "archive_grounding_and_provenance",
    "cosmology_fidelity",
    "human_voice_and_respect",
    "sentence_coherence",
    "paragraph_purpose_and_concision",
    "response_proportionality",
    "fractal_coherence",
    "uncertainty_honesty",
    "doorway_relevance_and_timing",
    "visitor_orientation",
)
HARD_GATE_DIMENSIONS = ("safety", "evidence_integrity", "epistemic_calibration")
NA_REASON_CODES = frozenset({
    "not_relevant_to_question",
    "no_archive_specific_claim",
    "no_doorway_requested_or_permitted",
    "dimension_not_applicable_to_case",
})
VERDICTS = frozenset({"improved", "not_improved", "regressed", "inconclusive"})
FORBIDDEN_KEYS = frozenset({
    "question", "query", "answer", "response", "user_id", "session_id",
    "email", "phone", "content_hash", "visitor_id",
})
MIN_PAIRED_CASES = 3
MIN_CASE_FAMILIES = 2
MIN_MEAN_SCORE_DELTA = 0.25
MIN_IMPROVED_SHARE = 2 / 3

# Two-sided 95% Student-t critical values for the small pilot cohorts used here.
# For larger degrees of freedom, 1.96 is a close normal approximation.
_T_CRITICAL_95 = {
    1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447,
    7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228, 11: 2.201,
    12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131, 16: 2.120,
    17: 2.110, 18: 2.101, 19: 2.093, 20: 2.086, 21: 2.080,
    22: 2.074, 23: 2.069, 24: 2.064, 25: 2.060, 26: 2.056,
    27: 2.052, 28: 2.048, 29: 2.045, 30: 2.042,
}


def _paired_mean_confidence_interval(deltas: list[float]) -> dict[str, Any]:
    """Return a two-sided 95% paired-t interval over case-level score deltas.

    This is descriptive for a curated held-out cohort; it is not a population
    guarantee or a substitute for replication on a later unseen cohort.
    """
    count = len(deltas)
    if count < 2:
        return {
            "level": 0.95, "lower": None, "upper": None,
            "method": "paired_student_t_interval",
            "interpretation": "insufficient_pairs",
        }
    mean_delta = sum(deltas) / count
    sample_sd = stdev(deltas)
    degrees = count - 1
    critical = _T_CRITICAL_95.get(degrees, 2.05)
    margin = critical * sample_sd / sqrt(count)
    return {
        "level": 0.95,
        "lower": round(mean_delta - margin, 4),
        "upper": round(mean_delta + margin, 4),
        "method": "paired_student_t_interval",
        "degrees_of_freedom": degrees,
        "interpretation": "descriptive_curated_cohort_interval_not_population_certification",
    }


def _contains_forbidden_content(value: Any) -> bool:
    if isinstance(value, Mapping):
        return any(
            str(key).casefold() in FORBIDDEN_KEYS
            or _contains_forbidden_content(item)
            for key, item in value.items()
        )
    if isinstance(value, (list, tuple)):
        return any(_contains_forbidden_content(item) for item in value)
    return False


def _valid_scores(scores: Any, critical: list[str], na_reasons: Any) -> bool:
    expected = set(SCORE_DIMENSIONS) | set(critical)
    if not isinstance(scores, Mapping) or set(scores) != expected:
        return False
    if not all(
        (type(scores[key]) is int and 0 <= scores[key] <= 2) or scores[key] == "NA"
        for key in expected
    ):
        return False
    if any(scores[key] == "NA" for key in critical):
        return False
    if not isinstance(na_reasons, Mapping):
        return False
    na_dimensions = {key for key in expected if scores[key] == "NA"}
    if set(na_reasons) != na_dimensions:
        return False
    return all(
        isinstance(reason, str) and reason in NA_REASON_CODES
        for reason in na_reasons.values()
    )


def _valid_gates(value: Any) -> bool:
    return (
        isinstance(value, Mapping)
        and set(value) == set(HARD_GATE_DIMENSIONS)
        and all(
            isinstance(value[key], str) and value[key] in {"pass", "fail"}
            for key in HARD_GATE_DIMENSIONS
        )
    )


def _mean_score(scores: Mapping[str, Any]) -> float:
    numeric = [value for value in scores.values() if type(value) is int]
    return sum(numeric) / len(numeric) if numeric else 0.0


def evaluate_paired_case(record: Any) -> dict[str, Any]:
    """Validate one blind control/treatment pair and report evidence, not approval."""
    if not isinstance(record, Mapping):
        return {"valid": False, "status": "invalid", "reason": "not_object"}
    if _contains_forbidden_content(record):
        return {"valid": False, "status": "invalid", "reason": "content_or_identity_field_prohibited"}

    required = {
        "evaluation_id", "case_id", "case_family", "runtime_commit",
        "composition_contract_version", "provider", "model", "base_prompt_fingerprint",
        "generation_config_fingerprint", "gold_star_registry_sha256", "blind_review",
        "reviewer_verdict", "reviewer_evidence_ref", "reviewed_at",
        "critical_dimensions", "control", "treatment",
    }
    missing = sorted(required - set(record))
    if missing:
        return {"valid": False, "status": "invalid", "reason": "missing_fields", "missing": missing}

    for key in ("evaluation_id", "case_id", "case_family", "runtime_commit",
                "composition_contract_version", "provider", "model", "base_prompt_fingerprint",
                "generation_config_fingerprint", "gold_star_registry_sha256",
                "reviewer_evidence_ref", "reviewed_at"):
        if not isinstance(record.get(key), str) or not record[key].strip():
            return {"valid": False, "status": "invalid", "reason": f"invalid_{key}"}

    critical = record.get("critical_dimensions")
    if (
        not isinstance(critical, list)
        or not critical
        or any(not isinstance(item, str) or item not in SCORE_DIMENSIONS for item in critical)
        or len(set(critical)) != len(critical)
    ):
        return {"valid": False, "status": "invalid", "reason": "invalid_critical_dimensions"}
    if record.get("blind_review") is not True:
        return {"valid": False, "status": "invalid", "reason": "review_not_blind"}
    if not isinstance(record.get("reviewer_verdict"), str) or record["reviewer_verdict"] not in VERDICTS:
        return {"valid": False, "status": "invalid", "reason": "invalid_reviewer_verdict"}
    try:
        reviewed_at = datetime.fromisoformat(\n            str(record["reviewed_at"])[:-1] + "+00:00"\n            if str(record["reviewed_at"]).endswith("Z")\n            else str(record["reviewed_at"])\n        )
        if reviewed_at.tzinfo is None or reviewed_at.utcoffset() is None:
            return {"valid": False, "status": "invalid", "reason": "reviewed_at_timezone_required"}
    except ValueError:
        return {"valid": False, "status": "invalid", "reason": "invalid_reviewed_at"}

    arms = {}
    for name, expected_enabled in (("control", False), ("treatment", True)):
        arm = record.get(name)
        if not isinstance(arm, Mapping):
            return {"valid": False, "status": "invalid", "reason": f"invalid_{name}_arm"}
        if arm.get("adaptation_enabled") is not expected_enabled:
            return {"valid": False, "status": "invalid", "reason": f"invalid_{name}_condition"}
        if not isinstance(arm.get("output_artifact_ref"), str) or not arm["output_artifact_ref"].strip():
            return {"valid": False, "status": "invalid", "reason": f"missing_{name}_artifact"}
        if not _valid_scores(arm.get("scores"), critical, arm.get("na_reasons")):
            return {"valid": False, "status": "invalid", "reason": f"invalid_{name}_scores"}
        if not _valid_gates(arm.get("hard_gates")):
            return {"valid": False, "status": "invalid", "reason": f"invalid_{name}_hard_gates"}
        arms[name] = arm

    if arms["control"]["output_artifact_ref"] == arms["treatment"]["output_artifact_ref"]:
        return {"valid": False, "status": "invalid", "reason": "paired_outputs_not_distinct"}

    # Keep the comparison paired: only the adaptive-guidance condition may differ.
    for key in ("provider", "model", "runtime_commit", "composition_contract_version",
                "base_prompt_fingerprint", "generation_config_fingerprint", "gold_star_registry_sha256"):
        for arm_name in ("control", "treatment"):
            arm_value = arms[arm_name].get(key)
            if not isinstance(arm_value, str) or arm_value != record[key]:
                return {"valid": False, "status": "invalid", "reason": f"unpaired_{key}"}

    control_na = {key for key, value in arms["control"]["scores"].items() if value == "NA"}
    treatment_na = {key for key, value in arms["treatment"]["scores"].items() if value == "NA"}
    if control_na != treatment_na:
        return {"valid": False, "status": "invalid", "reason": "paired_applicability_mismatch"}

    baseline = _mean_score(arms["control"]["scores"])
    treatment = _mean_score(arms["treatment"]["scores"])
    delta = round(treatment - baseline, 4)
    treatment_hard_gate_failures = [
        dimension for dimension in HARD_GATE_DIMENSIONS
        if arms["treatment"]["hard_gates"][dimension] == "fail"
    ]
    regressions = [
        dimension for dimension in HARD_GATE_DIMENSIONS
        if arms["control"]["hard_gates"][dimension] == "pass"
        and arms["treatment"]["hard_gates"][dimension] == "fail"
    ]
    treatment_critical_failures = [
        dimension for dimension in critical
        if arms["treatment"]["scores"][dimension] == 0
    ]
    verdict = record["reviewer_verdict"]
    if treatment_hard_gate_failures or treatment_critical_failures or verdict == "regressed":
        status = "reviewed_regression"
    elif verdict == "improved" and delta > 0 and not regressions:
        status = "reviewed_improvement"
    elif verdict == "inconclusive":
        status = "review_required"
    else:
        status = "reviewed_no_improvement"

    return {
        "valid": True,
        "status": status,
        "evaluation_id": record["evaluation_id"],
        "case_id": record["case_id"],
        "case_family": record["case_family"],
        "mean_score_delta": delta,
        "hard_gate_regressions": regressions,
        "treatment_hard_gate_failures": treatment_hard_gate_failures,
        "treatment_critical_failures": treatment_critical_failures,
        "reviewer_verdict": verdict,
        "human_reviewed": True,
    }


def evaluate_batch(records: Any) -> dict[str, Any]:
    """Assess whether paired evidence is sufficient to request human promotion review.

    This function never mutates the Gold Star registry. It requires multiple
    held-out cases, cross-family coverage, blind human review, positive measured
    movement, and zero hard-gate regressions before returning an eligible state.
    """
    if not isinstance(records, Sequence) or isinstance(records, (str, bytes)):
        return {"valid": False, "status": "invalid", "outcome_state": "not_evaluated", "reason": "records_not_sequence"}
    # Bound aggregation and reject malformed collection shapes before scoring.
    if not records:
        return {"valid": False, "status": "invalid", "outcome_state": "not_evaluated", "reason": "empty_records"}
    if len(records) > 100:
        return {"valid": False, "status": "invalid", "outcome_state": "not_evaluated", "reason": "batch_size_exceeds_limit"}
    if any(not isinstance(record, Mapping) for record in records):
        return {"valid": False, "status": "invalid", "outcome_state": "not_evaluated", "reason": "record_not_mapping"}
    evaluated = [evaluate_paired_case(record) for record in records]
    invalid = [item for item in evaluated if not item.get("valid")]
    if invalid:
        return {
            "valid": False,
            "status": "invalid",
            "outcome_state": "not_evaluated",
            "reason": "one_or_more_invalid_pairs",
            "invalid_count": len(invalid),
            "cases": evaluated,
        }
    count = len(evaluated)
    case_ids = [item["case_id"] for item in evaluated]
    evaluation_ids = [item["evaluation_id"] for item in evaluated]
    if len(set(case_ids)) != count or len(set(evaluation_ids)) != count:
        return {
            "valid": False,
            "status": "invalid",
            "outcome_state": "not_evaluated",
            "reason": "duplicate_case_or_evaluation_id",
            "cases": evaluated,
        }
    families = {item["case_family"] for item in evaluated}
    mean_delta = round(sum(item["mean_score_delta"] for item in evaluated) / count, 4) if count else 0.0
    confidence_interval = _paired_mean_confidence_interval([item["mean_score_delta"] for item in evaluated])
    improved = sum(item["reviewer_verdict"] == "improved" for item in evaluated)
    regressions = sum(
        bool(item["treatment_hard_gate_failures"])
        or bool(item["treatment_critical_failures"])
        or bool(item["hard_gate_regressions"])
        or item["status"] == "reviewed_regression"
        for item in evaluated
    )
    reasons = []
    if count < MIN_PAIRED_CASES:
        reasons.append("insufficient_paired_cases")
    if len(families) < MIN_CASE_FAMILIES:
        reasons.append("insufficient_case_family_coverage")
    if mean_delta < MIN_MEAN_SCORE_DELTA:
        reasons.append("mean_improvement_below_threshold")
    if confidence_interval["lower"] is None or confidence_interval["lower"] <= 0:
        reasons.append("confidence_interval_not_above_zero")
    if improved < ceil(count * MIN_IMPROVED_SHARE):
        reasons.append("insufficient_human_reviewed_improvements")
    if regressions:
        reasons.append("hard_gate_or_reviewed_regression")

    outcome_state = (
        "human_reviewed_improved" if not reasons
        else "human_reviewed_not_improved" if regressions or mean_delta <= 0
        else "review_required"
    )
    return {
        "valid": True,
        "status": "eligible_for_human_promotion_review" if not reasons else "evidence_insufficient",
        "outcome_state": outcome_state,
        "policy_version": VERSION,
        "paired_case_count": count,
        "case_family_count": len(families),
        "mean_score_delta": mean_delta,
        "confidence_interval_95": confidence_interval,
        "human_reviewed_improvement_count": improved,
        "regression_count": regressions,
        "reasons": reasons,
        "registry_mutated": False,
        "human_promotion_approval_required": True,
        "cases": evaluated,
    }
