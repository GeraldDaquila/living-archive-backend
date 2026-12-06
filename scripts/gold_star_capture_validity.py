"""Fail-closed validity checks for Gold Star matched-pair capture artifacts.

Evaluation-only helper. It does not alter visitor response behavior or production.
A pair is eligible for provider-attributable quality scoring only when both arms
have non-empty final answers and independently verified, matching provider/model
receipts with clean LLM provenance and no recovery/fallback contamination.
"""
from __future__ import annotations

from typing import Any


def arm_validity(arm: dict[str, Any], *, expected_provider: str, expected_model: str) -> list[str]:
    """Return stable reason codes; an empty list means this arm is attributable."""
    failures: list[str] = []
    response = str(arm.get("response") or "").strip()
    if not response:
        failures.append("empty_final_response")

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

    provenance = arm.get("response_provenance")
    provenance = provenance if isinstance(provenance, dict) else {}
    if provenance.get("llm_invoked") is not True:
        failures.append("final_provenance_not_llm")
    if str(provenance.get("class") or "").casefold() not in {
        "llm", "language_model", "model_generation"
    }:
        failures.append("final_provenance_class_not_clean_llm")
    if provenance.get("fallback_used") is True or provenance.get("recovery_used") is True:
        failures.append("final_response_recovery_or_fallback")
    if str(provenance.get("fallback_reason") or "").strip():
        failures.append("final_response_fallback_reason_present")
    return sorted(set(failures))


def pair_validity(record: dict[str, Any], *, expected_provider: str, expected_model: str) -> dict[str, Any]:
    """Validate both arms and shared treatment-only injection integrity."""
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
    return {
        "valid_for_provider_attributable_scoring": not control_failures and not treatment_failures and not pair_failures,
        "control_failures": control_failures,
        "treatment_failures": treatment_failures,
        "pair_failures": pair_failures,
    }
