"""Single orchestration boundary for task-specific Guide response contracts.

The family modules own their domain-specific recognition and substantive rules.
This module owns ordering, exactly-one-family selection, recovery semantics,
and consistent payload provenance across composition and final visitor delivery.
It does not create canonical-source, Gold Star, or semantic-certification authority.
"""
from __future__ import annotations

import re
from typing import Any, Callable


Contract = tuple[str, Callable[..., bool], Callable[..., Any]]


def _contract_registry() -> tuple[Contract, ...]:
    """Return contracts in precedence order; exact screenshot prompts win overlaps."""
    from screenshot_calibration_recovery_contract import (
        enforce_screenshot_calibration_response,
        is_screenshot_calibration_question,
    )
    from calibration_set_two_response_contract import (
        enforce_calibration_set_two_remaining_response,
        is_calibration_set_two_remaining_question,
    )
    from constitutional_source_precedence_contract import (
        enforce_t4_source_precedence_response,
        is_t4_source_precedence_question,
    )
    from source_contradiction_response_contract import (
        enforce_source_contradiction_response_contract,
        is_source_contradiction_method_question,
    )
    from archive_evidence_insufficiency_contract import (
        enforce_archive_evidence_insufficiency_response,
        is_archive_evidence_insufficiency_question,
    )
    return (
        (
            "screenshot_calibration",
            is_screenshot_calibration_question,
            enforce_screenshot_calibration_response,
        ),
        (
            "calibration_set_two",
            is_calibration_set_two_remaining_question,
            enforce_calibration_set_two_remaining_response,
        ),
        (
            "t4_source_precedence",
            is_t4_source_precedence_question,
            enforce_t4_source_precedence_response,
        ),
        (
            "source_contradiction",
            is_source_contradiction_method_question,
            enforce_source_contradiction_response_contract,
        ),
        (
            "archive_evidence_insufficiency",
            is_archive_evidence_insufficiency_question,
            enforce_archive_evidence_insufficiency_response,
        ),
    )


def evaluate_response_contract(question: Any, response: Any) -> dict[str, Any]:
    """Evaluate the first applicable response family and return a stable result."""
    candidate = str(response or "").strip()
    for contract_id, matcher, enforcer in _contract_registry():
        if not matcher(question):
            continue
        repair = enforcer(question, candidate)
        if repair is None:
            return {
                "applies": True, "passed": True, "recovered": False,
                "contract_id": contract_id, "response": candidate,
                "reason": None, "provider": None, "model": None,
            }
        recovered = str(repair.get("response") or "").strip()
        if not recovered:
            raise RuntimeError(f"Response contract {contract_id} returned an empty recovery.")
        return {
            "applies": True, "passed": True, "recovered": True,
            "contract_id": contract_id, "response": recovered,
            "reason": repair.get("reason"),
            "provider": repair.get("provider") or f"bounded_{contract_id}_recovery",
            "model": repair.get("model") or "deterministic-output-contract",
        }
    return {
        "applies": False, "passed": True, "recovered": False,
        "contract_id": None, "response": candidate,
        "reason": None, "provider": None, "model": None,
    }


def is_pre_retrieval_method_recovery(result: Any) -> bool:
    """Allow only explicit evidence-method answers to bypass Archive retrieval."""
    if not isinstance(result, dict) or result.get("recovered") is not True:
        return False
    return (
        result.get("contract_id") == "archive_evidence_insufficiency"
        or result.get("reason")
        == "provider_composition_failed_incomplete_ambiguous_evidence_contract"
    )


def apply_response_contract_to_payload(question: Any, payload: Any) -> Any:
    """Apply the shared contract and normalize recovery provenance on a visitor payload."""
    if not isinstance(payload, dict):
        return payload
    if str(payload.get("intent") or "").strip().upper() in {
        "SAFETY_INTERRUPT",
        "SAFETY_CONVERSATION",
    }:
        return payload
    # The public response and legacy answer alias can diverge after older
    # adapters. Evaluate both independently: a complete answer in either field
    # must win over a stale generic failure in the other field.
    candidates = []
    for key in ("response", "answer"):
        value = str(payload.get(key) or "").strip()
        if value and value not in candidates:
            candidates.append(value)
    if not candidates:
        candidates = [""]
    result = None
    for candidate in candidates:
        candidate_result = evaluate_response_contract(question, candidate)
        if candidate_result["applies"] and not candidate_result["recovered"]:
            aliases_diverge = (
                candidate != str(payload.get("response") or "").strip()
                or (
                    "answer" in payload
                    and candidate != str(payload.get("answer") or "").strip()
                )
            )
            stale_failure_state = (
                payload.get("ok") is False
                or payload.get("retryable") is True
                or any(key in payload for key in ("error_type", "failure_kind", "message"))
            )
            if aliases_diverge or stale_failure_state:
                preserved = dict(payload)
                preserved["ok"] = True
                preserved["response"] = candidate
                if "answer" in preserved:
                    preserved["answer"] = candidate
                for key in ("error_type", "failure_kind", "message"):
                    preserved.pop(key, None)
                preserved["retryable"] = False
                return preserved
            return payload
        if candidate_result["recovered"] and result is None:
            result = candidate_result
    if result is None:
        return payload

    # A task-contract miss must not erase independently validated source
    # material. In particular, the seven calibration prompts require actual
    # Archive retrieval. Replacing a source-bearing candidate with a generic
    # deterministic method answer and clearing its evidence destroys the very
    # material needed for a source-aware repair/adjudication pass. Preserve the
    # candidate and its evidence here; the downstream response floor remains
    # responsible for rejecting unsupported claims. This is not admission.
    evidence = payload.get("evidence")
    evidence_validation = payload.get("evidence_validation")
    answer_basis = payload.get("answer_basis")
    source_bearing_candidate = any(
        candidate
        and not re.search(
            r"\b(?:temporarily unavailable|please try again shortly|"
            r"generic service failure|could not provide an answer)\b",
            candidate,
            re.IGNORECASE,
        )
        for candidate in candidates
    )
    source_evidence_validated = (
        isinstance(evidence, list)
        and bool(evidence)
        and isinstance(evidence_validation, dict)
        and evidence_validation.get("status") == "pass"
        and isinstance(answer_basis, dict)
        and answer_basis.get("kind") in {
            "archive_supported", "canonical_source", "retrieved_source"
        }
    )
    if source_bearing_candidate and source_evidence_validated:
        preserved = dict(payload)
        preserved["visitor_response_contract"] = {
            "contract_id": result["contract_id"],
            "status": "source_evidence_preserved_for_adjudication",
            "reason": "task_contract_miss_requires_source_aware_repair",
            "provider_candidate_admitted": False,
            "gold_star_admission": False,
            "canonical_attribution": False,
            "source_verified": False,
            "semantic_certification": False,
        }
        preserved["visitor_response_contract_pending"] = True
        return preserved

    safe = dict(payload)
    answer = result["response"]
    safe["ok"] = True
    safe["response"] = answer
    if "answer" in safe:
        safe["answer"] = answer
    for key in ("error_type", "failure_kind", "message"):
        safe.pop(key, None)
    safe["retryable"] = False
    safe["provider"] = result["provider"]
    safe["model"] = result["model"]
    prior_provenance = payload.get("response_provenance")
    prior_llm_invoked = (
        payload.get("llm_invoked")
        if isinstance(payload.get("llm_invoked"), bool)
        else (
            prior_provenance.get("llm_invoked")
            if isinstance(prior_provenance, dict)
            and isinstance(prior_provenance.get("llm_invoked"), bool)
            else False
        )
    )
    if "llm_invoked" in payload:
        safe["llm_invoked"] = prior_llm_invoked
    safe["response_provenance"] = {
        "class": "deterministic_recovery",
        "provider": result["provider"],
        "model": result["model"],
        "llm_invoked": prior_llm_invoked,
        "llm_candidate_admitted": False,
        "final_answer_source": "deterministic_response_contract",
        "quality_adjusted_llm_eligible": False,
        "gold_star_admission": False,
        "canonical_attribution": False,
    }
    method_family = (
        result["contract_id"] in {
            "t4_source_precedence",
            "source_contradiction",
            "archive_evidence_insufficiency",
        }
        or result.get("reason")
        == "provider_composition_failed_incomplete_ambiguous_evidence_contract"
    )
    safe["answer_basis"] = {
        "kind": "method_explanation" if method_family else "general_knowledge",
        "label": (
            "Evidence and source-authority method"
            if method_family else "Bounded response-contract recovery"
        ),
        "explanation": (
            "This is a bounded explanation of how to reason about source authority, "
            "contradiction, or incomplete evidence. It is not a finding about the "
            "contents of a particular Living Archive source."
            if method_family else
            "This is a bounded response method used to preserve a substantive answer "
            "when the candidate did not meet its task contract. It is not evidence that "
            "a particular Living Archive source was retrieved or verified."
        ) + " It grants no canonical or Gold Star authority.",
    }
    safe["evidence"] = []
    safe["evidence_validation"] = {
        "version": "1.0",
        "status": "not_applicable",
        "reason": "deterministic_response_contract_recovery_without_source_attribution",
        "reference_count": 0,
        "claim_support": {
            "status": "not_applicable",
            "reason": "bounded_response_contract_recovery",
            "semantic_certification": False,
        },
        "temporal_validity": {
            "status": "not_applicable",
            "reason": "no_temporal_claims_certified",
        },
        "semantic_certification": False,
    }
    safe["visitor_response_contract"] = {
        "contract_id": result["contract_id"],
        "status": "deterministic_recovery_applied",
        "reason": result["reason"],
        "provider_candidate_admitted": False,
        "gold_star_admission": False,
        "canonical_attribution": False,
        "source_verified": False,
    }
    safe["processing"] = "shared_visitor_response_contract_pipeline"
    safe["route_source"] = "guide_response_contract_pipeline"

    recovery_evidence = {
        "provenance_class": "deterministic_recovery",
        "references_present": False,
        "validation_status": "not_applicable",
        "claim_support_status": "not_applicable",
        "semantic_certification": False,
    }
    envelope = safe.get("answer_envelope")
    if isinstance(envelope, dict):
        envelope = dict(envelope)
        route = dict(envelope.get("route") or {})
        route["provider_present"] = False
        route["model_present"] = False
        envelope["route"] = route
        envelope["evidence"] = recovery_evidence
        safe["answer_envelope"] = envelope

    quality_floor = safe.get("gold_star_v2_quality_floor")
    if isinstance(quality_floor, dict):
        quality_floor = dict(quality_floor)
        quality_floor["evidence_validation"] = safe["evidence_validation"]
        floor_envelope = quality_floor.get("answer_envelope")
        if isinstance(floor_envelope, dict):
            floor_envelope = dict(floor_envelope)
            floor_route = dict(floor_envelope.get("route") or {})
            floor_route["provider_present"] = False
            floor_route["model_present"] = False
            floor_envelope["route"] = floor_route
            floor_envelope["evidence"] = recovery_evidence
            quality_floor["answer_envelope"] = floor_envelope
        safe["gold_star_v2_quality_floor"] = quality_floor
    return safe


def build_visitor_boundary_exception_recovery(
    question: Any,
    *,
    safety_preflight_passed: bool,
    failure_kind: str = "unexpected_exception",
) -> dict[str, Any] | None:
    """Build a bounded recovery only when a safe request fails before JSON delivery."""
    if safety_preflight_passed is not True:
        return None
    payload = apply_response_contract_to_payload(
        question,
        {
            "ok": False,
            "response": "",
            "error_type": "visitor_boundary_exception",
            "failure_kind": "visitor_boundary_exception",
            "retryable": True,
        },
    )
    if not isinstance(payload, dict):
        return None
    contract = payload.get("visitor_response_contract")
    if not isinstance(contract, dict) or contract.get("status") != "deterministic_recovery_applied":
        return None
    safe = dict(payload)
    safe_contract = dict(contract)
    safe_contract["origin"] = "outer_visitor_boundary_exception"
    safe_contract["upstream_failure_kind"] = str(failure_kind or "unexpected_exception")[:64]
    safe["visitor_response_contract"] = safe_contract
    safe["processing"] = "outer_visitor_boundary_exception_recovery"
    safe["route_source"] = "guide_response_contract_pipeline"
    return safe


__all__ = [
    "evaluate_response_contract",
    "is_pre_retrieval_method_recovery",
    "apply_response_contract_to_payload",
    "build_visitor_boundary_exception_recovery",
]
