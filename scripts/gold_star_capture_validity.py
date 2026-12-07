"""Fail-closed validity checks for Gold Star matched-pair capture artifacts.

Evaluation-only helper. Uses the actual per-arm schema emitted by
scripts/capture_gold_star_matched_pairs.py. It does not alter visitor behavior.
"""
from __future__ import annotations

from typing import Any
import re


def arm_validity(arm: dict[str, Any], *, expected_provider: str, expected_model: str) -> list[str]:
    """Classify actual capture-runner arm records using stable failure codes."""
    failures: list[str] = []
    response = str(arm.get("response") or "").strip()
    if not response:
        failures.append("empty_final_response")

    if arm.get("http_status") != 200 or arm.get("ok") is not True:
        failures.append("visitor_boundary_response_not_successful")
    if arm.get("llm_invoked") is not True:
        failures.append("capture_runner_not_attributable_llm")
    if str(arm.get("provider") or "") != expected_provider:
        failures.append("arm_provider_mismatch")
    if str(arm.get("model") or "") != expected_model:
        failures.append("arm_model_mismatch")

    receipt = arm.get("provider_route_receipt")
    receipt = receipt if isinstance(receipt, dict) else {}
    if receipt.get("verified") is not True:
        failures.append("provider_route_receipt_unverified")
    if receipt.get("route_response_present") is not True:
        failures.append("provider_route_response_missing")
    if not str(receipt.get("invocation_id") or "").strip():
        failures.append("provider_invocation_id_missing")
    if str(receipt.get("provider") or "") != expected_provider:
        failures.append("provider_receipt_mismatch")
    if str(receipt.get("model") or "") != expected_model:
        failures.append("model_receipt_mismatch")
    receipt_hash = str(receipt.get("route_response_sha256") or "")
    final_hash = str(arm.get("final_response_sha256") or "")
    if not receipt_hash or not final_hash:
        failures.append("provider_vs_final_response_hash_missing")
    elif receipt_hash != final_hash:
        failures.append("provider_vs_final_response_hash_mismatch")

    provenance = arm.get("response_provenance")
    provenance = provenance if isinstance(provenance, dict) else {}
    provenance_class = str(provenance.get("class") or "").casefold()
    if provenance_class not in {"llm", "language_model", "model_generation"}:
        failures.append("final_provenance_class_not_clean_llm")
    if provenance.get("fallback_used") is True or provenance.get("recovery_used") is True:
        failures.append("final_response_recovery_or_fallback")
    if str(provenance.get("fallback_reason") or "").strip():
        failures.append("final_response_fallback_reason_present")

    attempts = arm.get("provider_boundary_attempts")
    attempts = attempts if isinstance(attempts, list) else []
    # Require boundary telemetry to corroborate the adapter receipt. A receipt
    # alone must not let an arm with absent/failed route history pass attribution.
    if not any(
        isinstance(item, dict) and item.get("provider_invoked") is True
        and item.get("outcome") == "provider_response"
        and str(item.get("provider") or "") == expected_provider
        and str(item.get("model") or "") == expected_model
        for item in attempts
    ):
        failures.append("provider_boundary_success_not_observed")
    # Failed same-lane attempts are history, not proof that the delivered final
    # answer is unattributable. Preserve them as warnings; reject lane substitution.
    for item in attempts:
        if not isinstance(item, dict) or item.get("provider_invoked") is not True:
            continue
        if str(item.get("provider") or "") != expected_provider:
            failures.append("provider_boundary_attempt_provider_mismatch")
        if str(item.get("model") or "") != expected_model:
            failures.append("provider_boundary_attempt_model_mismatch")
    return sorted(set(failures))


def arm_attempt_history_warnings(arm: dict[str, Any]) -> list[str]:
    """Report transient attempt failures without invalidating verified final output."""
    attempts = arm.get("provider_boundary_attempts")
    attempts = attempts if isinstance(attempts, list) else []
    warnings = []
    if any(
        isinstance(item, dict) and item.get("provider_invoked") is True
        and item.get("outcome") not in {"attempt_started", "provider_response"}
        for item in attempts
    ):
        warnings.append("provider_attempt_nonresponse_before_or_alongside_success")
    if any(
        isinstance(item, dict) and str(item.get("fallback_reason") or "").strip()
        for item in attempts
    ):
        warnings.append("provider_attempt_fallback_or_retry_reason_recorded")
    return sorted(set(warnings))


def pair_validity(
    record: dict[str, Any], *, expected_provider: str, expected_model: str,
    expected_candidate_id: str | None = None,
    expected_candidate_sha256: str | None = None,
) -> dict[str, Any]:
    """Validate both real arm records and candidate treatment-only integrity."""
    control = record.get("control")
    treatment = record.get("treatment")
    control = control if isinstance(control, dict) else {}
    treatment = treatment if isinstance(treatment, dict) else {}
    control_failures = arm_validity(
        control, expected_provider=expected_provider, expected_model=expected_model
    )
    treatment_failures = arm_validity(
        treatment, expected_provider=expected_provider, expected_model=expected_model
    )
    injection_ok = (
        treatment.get("candidate_injected") is True
        and control.get("candidate_injected") is not True
        and bool(treatment.get("candidate_id"))
        and treatment.get("candidate_id") == control.get("candidate_id")
        and bool(treatment.get("candidate_sha256"))
        and treatment.get("candidate_sha256") == control.get("candidate_sha256")
    )
    pair_failures = [] if injection_ok else ["candidate_treatment_only_injection_not_verified"]
    candidate_id = str(treatment.get("candidate_id") or "")
    candidate_sha256 = str(treatment.get("candidate_sha256") or "")
    if not candidate_id.strip():
        pair_failures.append("candidate_identity_blank")
    if not re.fullmatch(r"[0-9a-fA-F]{64}", candidate_sha256):
        pair_failures.append("candidate_sha256_not_valid_digest")
    if expected_candidate_id is not None and candidate_id != expected_candidate_id:
        pair_failures.append("candidate_identity_does_not_match_registered_contract")
    if expected_candidate_sha256 is not None and candidate_sha256 != expected_candidate_sha256:
        pair_failures.append("candidate_hash_does_not_match_registered_contract")
    return {
        "valid_for_provider_attributable_scoring": not control_failures and not treatment_failures and not pair_failures,
        "control_failures": control_failures,
        "treatment_failures": treatment_failures,
        "pair_failures": pair_failures,
        "control_attempt_history_warnings": arm_attempt_history_warnings(control),
        "treatment_attempt_history_warnings": arm_attempt_history_warnings(treatment),
    }
