#!/usr/bin/env python3
"""Capture same-provider, same-model Gold Star control/treatment pairs locally.

The candidate application is exercised through its complete ASGI visitor boundary.
No Render service is deployed or queried. Outputs are synthetic evaluation material;
the blind review package and unblinding key are emitted separately.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import random
import subprocess
from contextvars import ContextVar
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
CASE_SET_PATH = ROOT / "docs" / "qa" / "gold_star_matched_pair_cases.json"
TARGET_LESSON_ID = "gs-2026-11-23-community-rule-design-liberty-shared-obligations"
CASE_IDS = (
    "heldout-community-rule-design-transfer-001",
    "heldout-community-rule-necessity-002",
    "heldout-community-rule-burdens-003",
)
CAPTURE_CONTEXT: ContextVar[dict[str, Any] | None] = ContextVar(
    "gold_star_matched_pair_capture", default=None
)


def _sha256(value: bytes | str) -> str:
    raw = value.encode("utf-8") if isinstance(value, str) else value
    return hashlib.sha256(raw).hexdigest()


def _git_sha() -> str:
    return subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
    ).strip()


def _install_observers(composition, main_module):
    """Observe Gold Star application and Provider Bank adapter receipts in isolated QA."""
    import provider_bank as provider_bank_module
    original_provider_boundary_sink = provider_bank_module.get_provider_boundary_diagnostic_sink()
    original_contribution = composition._gold_star_active_quality_contribution
    original_normalizer = composition._normalize_gold_star_provider_adjudication
    original_route = composition.route_with_model_bank
    original_system_builder = composition._build_general_guide_system_message
    original_claim_adjudication = main_module._adjudicate_final_visitor_claims

    def observe_system_builder(question, **kwargs):
        system_message = original_system_builder(question, **kwargs)
        state = CAPTURE_CONTEXT.get()
        if state is not None:
            # Rebuild the same request's non-adaptive base contract by removing
            # only the two explicit treatment switches. This verifies that the
            # arms differ by the governed Gold Star contribution, not by an
            # unrelated question/context/system-contract change.
            base_kwargs = dict(kwargs)
            base_kwargs["has_gold_star_guidance"] = False
            base_kwargs["gold_star_quality_instruction"] = ""
            base_system_message = original_system_builder(question, **base_kwargs)
            state["base_system_prompt_sha256"] = _sha256(base_system_message)
        return system_message

    def observe_contribution(query):
        result = original_contribution(query)
        state = CAPTURE_CONTEXT.get()
        if state is not None and isinstance(result, dict):
            state["retrieved_candidates"] = [
                {
                    "benchmark_id": str(item.get("benchmark_id") or ""),
                    "role": str(item.get("role") or ""),
                    "activation_condition": str(item.get("activation_condition") or ""),
                }
                for item in result.get("candidates", [])
                if isinstance(item, dict)
            ]
        return result

    def observe_adjudication(value, *, response, candidates):
        result = original_normalizer(value, response=response, candidates=candidates)
        state = CAPTURE_CONTEXT.get()
        if state is not None:
            state["provider_adjudication"] = {
                "status": result.get("status"),
                "selected_candidate_ids": list(result.get("selected_candidate_ids") or []),
                "rejection_reason_codes": list(result.get("rejection_reason_codes") or []),
                "application_evidence_present": bool(result.get("application_evidence_present")),
                "application_evidence_candidate_ids": list(
                    result.get("application_evidence_candidate_ids") or []
                ),
                "application": str(result.get("application") or "not_observed"),
            }
        return result

    def suppress_auxiliary_claim_adjudication(*args, **kwargs):
        state = CAPTURE_CONTEXT.get()
        if state is None:
            return original_claim_adjudication(*args, **kwargs)
        state["auxiliary_claim_adjudication"] = {
            "status": "not_run",
            "reason": "isolated_matched_pair_composition_provider_budget",
        }
        return {
            "version": "1.0",
            "status": "unassessed",
            "reason": "isolated_matched_pair_composition_provider_budget",
            "claims": [],
            "claim_count": 0,
        }

    def observe_provider_boundary(record):
        state = CAPTURE_CONTEXT.get()
        if state is not None:
            state.setdefault("provider_boundary_attempts", []).append({
                "provider_invoked": record.get("provider_invoked") is True,
                "provider": str(record.get("provider") or ""),
                "model": str(record.get("model") or ""),
                "outcome": str(record.get("outcome") or "unknown"),
                "fallback_reason": str(record.get("fallback_reason") or "") or None,
                "operation": str(record.get("operation") or ""),
                "elapsed_seconds": record.get("elapsed_seconds"),
            })

    provider_bank_module.set_provider_boundary_diagnostic_sink(observe_provider_boundary)

    def observe_route(**kwargs):
        state = CAPTURE_CONTEXT.get()
        if state is not None:
            messages = kwargs.get("messages")
            if isinstance(messages, list) and len(messages) >= 2:
                system_message = messages[0] if isinstance(messages[0], dict) else {}
                user_message = messages[-1] if isinstance(messages[-1], dict) else {}
                state["route_input_system_prompt_sha256"] = _sha256(
                    str(system_message.get("content") or "")
                )
                state["user_content_sha256"] = _sha256(
                    str(user_message.get("content") or "")
                )
            state["provider_bank_route_invoked"] = True
            state["route_operation"] = str(kwargs.get("operation") or "")
            state["max_tokens"] = kwargs.get("max_tokens")
            schema = kwargs.get("schema")
            state["schema_sha256"] = (
                _sha256(json.dumps(schema, sort_keys=True, separators=(",", ":")))
                if isinstance(schema, dict) else None
            )
            state["schema_mode"] = schema.get("mode") if isinstance(schema, dict) else None
        routed = original_route(**kwargs)
        # Capture Provider Bank success receipt and parsed answer before any
        # downstream visitor finalizer can replace or recover that answer.
        if state is not None and isinstance(routed, dict):
            parsed = routed.get("parsed")
            parsed = parsed if isinstance(parsed, dict) else routed
            route_response = str(parsed.get("response") or parsed.get("answer") or "")
            state["provider_route_receipt"] = {
                "verified": routed.get("_provider_execution_verified") is True,
                "invocation_id": str(routed.get("_provider_invocation_id") or ""),
                "provider": str(routed.get("provider") or ""),
                "model": str(routed.get("model") or ""),
                "route_response_sha256": _sha256(route_response) if route_response else "",
                "route_response_present": bool(route_response),
            }
        elif state is not None:
            state["provider_route_receipt"] = {
                "verified": False, "invocation_id": "", "provider": "", "model": "",
                "route_response_sha256": "", "route_response_present": False,
            }
        return routed

    composition._gold_star_active_quality_contribution = observe_contribution
    composition._normalize_gold_star_provider_adjudication = observe_adjudication
    composition.route_with_model_bank = observe_route
    composition._build_general_guide_system_message = observe_system_builder
    main_module._adjudicate_final_visitor_claims = suppress_auxiliary_claim_adjudication

    def restore():
        provider_bank_module.set_provider_boundary_diagnostic_sink(original_provider_boundary_sink)
        composition._gold_star_active_quality_contribution = original_contribution
        composition._normalize_gold_star_provider_adjudication = original_normalizer
        composition.route_with_model_bank = original_route
        composition._build_general_guide_system_message = original_system_builder
        main_module._adjudicate_final_visitor_claims = original_claim_adjudication

    return restore


def _load_cases(case_set_path: Path = CASE_SET_PATH):
    """Load a pre-registered held-out suite and its explicit target lesson."""
    suite = json.loads(Path(case_set_path).read_text(encoding="utf-8"))
    if not isinstance(suite, dict):
        raise RuntimeError("Held-out evaluation case set must be a JSON object.")
    raw_cases = suite.get("cases", [])
    if not isinstance(raw_cases, list) or not raw_cases:
        raise RuntimeError("Held-out evaluation case set must contain a non-empty cases list.")
    if "case_ids" not in suite:
        raise RuntimeError("Held-out evaluation suite must explicitly preregister its case_ids list.")
    by_id = {}
    for item in raw_cases:
        if not isinstance(item, dict):
            raise RuntimeError("Held-out evaluation cases must be JSON objects.")
        case_id = item.get("case_id")
        if not isinstance(case_id, str) or not case_id.strip() or case_id != case_id.strip():
            raise RuntimeError("Each held-out evaluation case must have a trimmed, non-empty string case_id.")
        if case_id in by_id:
            raise RuntimeError(f"Held-out evaluation case IDs must be unique: {case_id}")
        by_id[case_id] = item
    configured_ids = suite["case_ids"]
    if not isinstance(configured_ids, list):
        raise RuntimeError("Configured held-out case_ids must be a list of non-empty strings.")
    if not all(isinstance(case_id, str) and case_id.strip() and case_id == case_id.strip() for case_id in configured_ids):
        raise RuntimeError("Configured held-out case_ids must be a list of trimmed, non-empty strings.")
    case_ids = list(configured_ids)
    if len(case_ids) < 3 or len(set(case_ids)) != len(case_ids):
        raise RuntimeError("Held-out evaluation requires at least three distinct case IDs.")
    if set(case_ids) != set(by_id):
        raise RuntimeError("Configured case_ids must select the entire case corpus; omitted or extra cases are not allowed.")
    missing = [case_id for case_id in case_ids if case_id not in by_id]
    if missing:
        raise RuntimeError("Held-out evaluation cases missing: " + ", ".join(missing))
    cases = [by_id[case_id] for case_id in case_ids]
    evaluation_id = suite.get("evaluation_id")
    if not isinstance(evaluation_id, str) or not evaluation_id.strip():
        raise RuntimeError("Held-out evaluation suite must declare a non-empty string evaluation_id.")
    for item in cases:
        if not isinstance(item.get("query"), str) or not item["query"].strip():
            raise RuntimeError(f"Held-out case {item['case_id']} must declare a non-empty string query.")
        if not isinstance(item.get("case_family"), str) or not item["case_family"].strip():
            raise RuntimeError(f"Held-out case {item['case_id']} must declare a non-empty string case_family.")
        if "critical_dimensions" not in item or not isinstance(item["critical_dimensions"], list) or not item["critical_dimensions"] or not all(isinstance(entry, str) and entry.strip() for entry in item["critical_dimensions"]):
            raise RuntimeError(f"Held-out case {item['case_id']} critical_dimensions must be a non-empty list of non-empty strings.")
        if "rubric" not in item or not isinstance(item["rubric"], list) or not item["rubric"] or not all(isinstance(entry, str) and entry.strip() for entry in item["rubric"]):
            raise RuntimeError(f"Held-out case {item['case_id']} rubric must be a non-empty list of non-empty strings.")
    families = {item["case_family"] for item in cases}
    if len(families) < 2:
        raise RuntimeError("Held-out evaluation requires at least two named case families.")
    target_id = suite.get("target_benchmark_id")
    if not isinstance(target_id, str) or not target_id.strip() or target_id != target_id.strip():
        raise RuntimeError("Held-out evaluation suite must explicitly name a trimmed, non-empty string target_benchmark_id.")
    return suite, cases, target_id


def _safe_provider_identity(payload: dict) -> tuple[str, str, bool]:
    provenance = payload.get("response_provenance")
    provenance = provenance if isinstance(provenance, dict) else {}
    provider = str(provenance.get("provider") or payload.get("provider") or "").strip()
    model = str(provenance.get("model") or payload.get("model") or "").strip()
    identity = (provider + " " + model).casefold()
    deterministic_markers = (
        "deterministic", "fallback", "recovery", "gold_standard_registry",
        "extractive", "approved-reference",
    )
    attributable = (
        bool(provider)
        and bool(model)
        and provenance.get("llm_invoked") is True
        and str(provenance.get("class") or "").casefold() in {
            "llm", "language_model", "model_generation"
        }
        and not any(marker in identity for marker in deterministic_markers)
    )
    return provider, model, bool(attributable)


def _matching_provider_receipt(attempts: list[dict], expected_operation: str) -> dict | None:
    """Return only a successful adapter receipt matching this request's route operation."""
    if not expected_operation:
        return None
    return next((
        item for item in reversed(attempts)
        if item.get("provider_invoked") is True
        and item.get("outcome") == "provider_response"
        and item.get("operation") == expected_operation
    ), None)


def _receipt_confirms_provider_response(provenance_claims_llm: bool, provider: str, model: str, receipt: dict | None) -> bool:
    """Fail closed unless the successful adapter receipt matches final provenance."""
    return bool(
        provenance_claims_llm and isinstance(receipt, dict)
        and receipt.get("provider_invoked") is True
        and receipt.get("outcome") == "provider_response"
        and str(receipt.get("provider") or "") == str(provider or "")
        and str(receipt.get("model") or "") == str(model or "")
    )


def _exact_provider_model_candidates(candidates: list[dict], provider: str, model: str) -> list[dict]:
    """Return only the exact pinned lane; never admit sibling-model fallback."""
    return [
        item for item in candidates
        if str(item.get("provider") or "").strip() == str(provider or "").strip()
        and str(item.get("model") or "").strip() == str(model or "").strip()
    ]


def _choose_provider_candidate(eligible: list[dict], provider: str = "", model: str = "") -> dict:
    """Choose one exact eligible provider/model pair; never silently substitute."""
    provider = str(provider or "").strip()
    model = str(model or "").strip()
    if bool(provider) != bool(model):
        raise ValueError("Both --provider and --model must be supplied together.")
    if provider and model:
        candidate = next((
            item for item in eligible
            if str(item.get("provider") or "").strip() == provider
            and str(item.get("model") or "").strip() == model
        ), None)
        if candidate is None:
            raise RuntimeError(
                f"The pinned provider/model is not eligible for this operation: {provider}/{model}"
            )
        return candidate
    if not eligible:
        raise RuntimeError("No eligible provider/model is configured in this GitHub Actions runner.")
    return eligible[0]


def _effective_max_tokens(provider: str, model: str, operation: str, requested: int) -> int:
    """Mirror Provider Bank model/operation ceilings for the captured payload fingerprint."""
    import provider_bank

    effective = max(1, int(requested))
    model_limit = int(
        provider_bank.MODEL_LIMITS.get((provider, model), {}).get("max_completion_tokens", 0) or 0
    )
    operation_limit = int(
        provider_bank.OPERATION_MODEL_LIMITS.get((operation, provider, model), 0) or 0
    )
    if operation_limit > 0:
        model_limit = min(model_limit, operation_limit) if model_limit > 0 else operation_limit
    return min(effective, model_limit) if model_limit > 0 else effective


def _generation_config_for_lane(provider: str, model: str, arm_state: dict) -> dict:
    """Fingerprint the effective provider payload settings, not another lane's defaults."""
    common = {
        "operation": arm_state.get("route_operation"),
        "provider": provider,
        "model": model,
        "schema_mode": arm_state.get("schema_mode"),
        "schema_sha256": arm_state.get("schema_sha256"),
        "requested_max_tokens": arm_state.get("requested_max_tokens"),
        "effective_max_tokens": arm_state.get("max_tokens"),
        "provider_timeout_seconds": arm_state.get("provider_timeout_seconds"),
        "evaluation_retry_policy": "one exact pinned provider/model; no alternate lane",
    }
    if provider == "gemini":
        return {
            **common,
            "max_output_tokens": arm_state.get("max_tokens"),
            "temperature": "not_supplied_provider_default",
            "top_p": "not_supplied_provider_default",
            "response_mime_type": (
                "omitted_text_mode"
                if arm_state.get("schema_mode") == "text"
                else "application/json"
            ),
            "response_schema_transform": (
                "gemini_compatible_drop_additionalProperties"
                if arm_state.get("schema_sha256") else "none"
            ),
            "system_instruction": "separate_systemInstruction",
            "thinking_level": "low",
            "transport_retry_policy": "single_http_attempt_no_sdk_retry",
        }
    if provider == "groq":
        return {
            **common,
            "max_completion_tokens": arm_state.get("max_tokens"),
            "temperature": 0.0,
            "top_p": "not_supplied_provider_default",
            "stop": "not_supplied",
            "presence_penalty": "not_supplied_provider_default",
            "frequency_penalty": "not_supplied_provider_default",
            "chat_template_kwargs": "not_supplied",
            "extra_body": "not_supplied",
            "response_format": (
                "omitted_text_mode" if arm_state.get("schema_mode") == "text"
                else "json_schema" if arm_state.get("schema_sha256") else "json_object"
            ),
            "reasoning_effort": (
                "none" if model == "qwen/qwen3.8-27b"
                else "low" if model.startswith("openai/gpt-oss-") else "provider_default"
            ),
            "reasoning_format": "hidden" if model == "qwen/qwen3.8-27b" else "not_supplied",
            "include_reasoning": False if model.startswith("openai/gpt-oss-") else "not_applicable",
            "provider_sdk_max_retries": 0 if arm_state.get("provider_timeout_seconds") is not None else "not_invoked",
        }
    if provider == "workers_ai":
        return {
            **common,
            "max_tokens": arm_state.get("max_tokens"),
            "temperature": 0.0,
            "response_format": (
                "omitted_text_mode" if arm_state.get("schema_mode") == "text"
                else "json_schema" if arm_state.get("schema_sha256") else "json_object"
            ),
            "options_reject_if_busy": True,
            "chat_template_kwargs": (
                {"enable_thinking": False}
                if model == "@cf/google/gemma-4-26b-a4b-it" else "not_supplied"
            ),
            "message_adapter": "_workers_normalize_messages",
            "transport_retry_policy": "single_http_attempt_no_provider_sdk_retry",
        }
    raise ValueError(f"Matched-pair generation fingerprint is not defined for provider: {provider}")


async def _request_arm(client, evaluation_context, provider, model, query, arm, request_deadline_seconds):
    import httpx

    state: dict[str, Any] = {
        "retrieved_candidates": [],
        "provider_route_receipt": None,
        "auxiliary_claim_adjudication": None,
        "base_system_prompt_sha256": None,
        "route_input_system_prompt_sha256": None,
        "user_content_sha256": None,
        "route_operation": None,
        "max_tokens": None,
        "schema_sha256": None,
        "schema_mode": None,
        "provider_timeout_seconds": None,
        "provider_bank_route_invoked": False,
        "provider_boundary_attempts": [],
        "provider_adjudication": {
            "status": "not_observed",
            "selected_candidate_ids": [],
            "rejection_reason_codes": [],
            "application_evidence_present": False,
            "application_evidence_candidate_ids": [],
            "application": "not_observed",
        },
    }
    token = CAPTURE_CONTEXT.set(state)
    try:
        try:
            with evaluation_context(arm=arm, provider=provider, model=model):
                response = await asyncio.wait_for(
                    client.post("/api/query", json={"query": query}),
                    timeout=request_deadline_seconds,
                )
            status_code = response.status_code
            try:
                payload = response.json()
            except ValueError:
                payload = {}
            error_type = None
        except asyncio.TimeoutError:
            status_code = None
            payload = {}
            error_type = "ASGIRequestDeadlineExceeded"
        except httpx.HTTPError as exc:
            status_code = None
            payload = {}
            error_type = type(exc).__name__
        if not isinstance(payload, dict):
            payload = {}
        actual_provider, actual_model, provenance_claims_llm = _safe_provider_identity(payload)
        boundary_attempts = list(state.get("provider_boundary_attempts") or [])
        expected_operation = str(state.get("route_operation") or "")
        actual_invocation = _matching_provider_receipt(boundary_attempts, expected_operation)
        llm_invoked = _receipt_confirms_provider_response(
            provenance_claims_llm, actual_provider, actual_model, actual_invocation
        )
        boundary_summary = {
            "provider_invoked": bool(actual_invocation),
            "provider": actual_invocation.get("provider") if actual_invocation else None,
            "model": actual_invocation.get("model") if actual_invocation else None,
            "outcome": actual_invocation.get("outcome") if actual_invocation else "no_matching_successful_receipt",
            "fallback_reason": actual_invocation.get("fallback_reason") if actual_invocation else "operation_or_receipt_mismatch",
            "source": "provider_bank_adapter_boundary",
        }
        return {
            "http_status": status_code,
            "transport_error_type": error_type,
            "ok": payload.get("ok") is True,
            "response": str(payload.get("response") or ""),
            "final_response_sha256": _sha256(str(payload.get("response") or "")),
            "provider_route_receipt": state.get("provider_route_receipt"),
            "request_id": str(payload.get("request_id") or ""),
            "provider": actual_provider,
            "model": actual_model,
            "llm_invoked": llm_invoked,
            "provider_boundary_diagnostic": boundary_summary,
            "provider_boundary_attempts": boundary_attempts,
            "response_provenance": payload.get("response_provenance") or {},
            "answer_envelope": payload.get("answer_envelope"),
            "retrieved_candidates": state["retrieved_candidates"],
            "provider_adjudication": state["provider_adjudication"],
            "auxiliary_claim_adjudication": state["auxiliary_claim_adjudication"],
            "base_system_prompt_sha256": state["base_system_prompt_sha256"],
            "route_input_system_prompt_sha256": state["route_input_system_prompt_sha256"],
            "user_content_sha256": state["user_content_sha256"],
            "route_operation": state["route_operation"],
            "max_tokens": state["max_tokens"],
            "schema_sha256": state["schema_sha256"],
            "schema_mode": state["schema_mode"],
            "provider_timeout_seconds": state["provider_timeout_seconds"],
            "route_source": payload.get("route_source"),
            "deployment_commit_sha": payload.get("deployment_commit_sha"),
        }
    finally:
        CAPTURE_CONTEXT.reset(token)


def _valid_checkpoint_timestamp(value: str) -> bool:
    """Accept bounded ISO-8601 timestamps with a terminal UTC marker or offset."""
    if not isinstance(value, str) or len(value) > 64:
        return False
    normalized = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        parsed = datetime.fromisoformat(normalized)
    except (TypeError, ValueError):
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() is not None


def _write_capture_checkpoint(output_dir: Path, checkpoint: dict) -> Path:
    """Atomically persist partial arm progress, never final/review/key artifacts."""
    if not isinstance(checkpoint, dict) or checkpoint.get("status") != "in_progress":
        raise ValueError("Capture checkpoint must be an in-progress object.")
    if not isinstance(checkpoint.get("arms"), list):
        raise ValueError("Capture checkpoint must contain an arms list.")
    if type(checkpoint.get("completed_arm_count")) is not int:
        raise ValueError("Capture checkpoint completed-arm count must be an integer.")
    if checkpoint["completed_arm_count"] != len(checkpoint["arms"]):
        raise ValueError("Capture checkpoint completed-arm count must match progress records.")
    if not isinstance(checkpoint.get("evaluation_id"), str) or not checkpoint["evaluation_id"]:
        raise ValueError("Capture checkpoint must identify its evaluation.")
    if not isinstance(checkpoint.get("runtime_commit"), str) or not checkpoint["runtime_commit"]:
        raise ValueError("Capture checkpoint must identify its runtime commit.")
    if type(checkpoint.get("case_count")) is not int or checkpoint["case_count"] < 1:
        raise ValueError("Capture checkpoint must declare a positive integer case count.")
    if checkpoint.get("schema_version") not in (None, "1.0"):
        raise ValueError("Capture checkpoint schema version must be 1.0.")
    if checkpoint["case_count"] > 1000:
        raise ValueError("Capture checkpoint case count exceeds the progress-artifact bound.")
    if checkpoint["completed_arm_count"] > 2000:
        raise ValueError("Capture checkpoint arm count exceeds the progress-artifact bound.")
    for field in ("last_attempted_case_index", "last_completed_case_index"):
        value = checkpoint.get(field)
        if value is not None and (
            type(value) is not int or not 1 <= value <= checkpoint["case_count"]
        ):
            raise ValueError(f"Capture checkpoint {field} must be a valid case index.")
    for field in ("last_attempted_arm", "last_completed_arm"):
        value = checkpoint.get(field)
        if value is not None and (
            not isinstance(value, str) or value not in {"control", "treatment"}
        ):
            raise ValueError(f"Capture checkpoint {field} must be a known arm.")
    for field in ("evaluation_id", "runtime_commit", "provider", "model"):
        value = checkpoint.get(field)
        if value is not None and (
            not isinstance(value, str) or not value or len(value) > 128
            or any(character.isspace() for character in value)
        ):
            raise ValueError(f"Capture checkpoint {field} must be a bounded identifier.")
    if checkpoint.get("note") is not None and checkpoint.get("note") != "Partial capture evidence only; not attested or a completed evaluation.":
        raise ValueError("Capture checkpoint note must use the fixed partial-evidence disclaimer.")
    # Persist only a deliberately small, public progress schema. Arm outputs
    # contain response/provenance payloads and may acquire new sensitive fields
    # over time; copying arbitrary nested result dictionaries here would make a
    # denylist fragile and could leak final evidence into the partial artifact.
    allowed_checkpoint_fields = {
        "schema_version", "status", "evaluation_id", "runtime_commit",
        "provider", "model", "case_count", "completed_arm_count", "arms",
        "note", "in_flight_arm", "last_attempted_case_index",
        "last_attempted_arm", "last_completed_case_index",
        "last_completed_arm",
    }
    if set(checkpoint) - allowed_checkpoint_fields:
        raise ValueError("Capture checkpoint contains fields outside the progress schema.")
    if not all(
        isinstance(arm, dict)
        and set(arm) <= {"case_index", "case_id", "arm"}
        and type(arm.get("case_index")) is int
        and 1 <= arm["case_index"] <= checkpoint["case_count"]
        and isinstance(arm.get("case_id"), str)
        and 1 <= len(arm["case_id"]) <= 256
        and not any(character.isspace() for character in arm["case_id"])
        and isinstance(arm.get("arm"), str)
        and arm.get("arm") in {"control", "treatment"}
        for arm in checkpoint["arms"]
    ):
        raise ValueError("Capture checkpoint arms must contain progress metadata only.")
    arm_keys = [(arm["case_index"], arm["arm"]) for arm in checkpoint["arms"]]
    if len(arm_keys) != len(set(arm_keys)):
        raise ValueError("Capture checkpoint cannot repeat a case/arm progress record.")
    # The runner appends each case's arms in execution order, then advances
    # to the next case. Enforce that progression so a valid-looking list
    # cannot claim skipped cases, reversed case order, or >2 arms per case.
    case_progress = []
    for arm in checkpoint["arms"]:
        case_index = arm["case_index"]
        if not case_progress or case_progress[-1]["case_index"] != case_index:
            if case_progress and case_progress[-1]["arm_count"] != 2:
                raise ValueError("Capture checkpoint cannot advance past an incomplete case pair.")
            if case_index != len(case_progress) + 1:
                raise ValueError("Capture checkpoint case progress must be sequential from case 1.")
            case_progress.append({"case_index": case_index, "arm_count": 0, "arms": []})
        case_progress[-1]["arm_count"] += 1
        case_progress[-1]["arms"].append(arm["arm"])
        expected_order = (
            ["control", "treatment"]
            if case_index % 2 == 1
            else ["treatment", "control"]
        )
        if case_progress[-1]["arms"] != expected_order[:case_progress[-1]["arm_count"]]:
            raise ValueError("Capture checkpoint completed arms must follow the runner's counterbalanced order.")
    case_ids_by_index = {}
    for arm in checkpoint["arms"]:
        prior_case_id = case_ids_by_index.setdefault(arm["case_index"], arm["case_id"])
        if prior_case_id != arm["case_id"]:
            raise ValueError("Capture checkpoint case ID must remain stable across arms.")
    last_completed_index = checkpoint.get("last_completed_case_index")
    last_completed_arm = checkpoint.get("last_completed_arm")
    if (last_completed_index is None) != (last_completed_arm is None):
        raise ValueError("Capture checkpoint last-completed case and arm must be supplied together.")
    if last_completed_index is not None and checkpoint["arms"] and (
        (last_completed_index, last_completed_arm)
        != (checkpoint["arms"][-1]["case_index"], checkpoint["arms"][-1]["arm"])
    ):
        raise ValueError("Capture checkpoint last-completed metadata must identify the most recent completed arm.")
    if last_completed_index is not None and not checkpoint["arms"]:
        raise ValueError("Capture checkpoint cannot summarize a completed arm without completed records.")
    last_attempted_index = checkpoint.get("last_attempted_case_index")
    last_attempted_arm = checkpoint.get("last_attempted_arm")
    if (last_attempted_index is None) != (last_attempted_arm is None):
        raise ValueError("Capture checkpoint last-attempted case and arm must be supplied together.")
    in_flight = checkpoint.get("in_flight_arm")
    if in_flight is not None and not (
        isinstance(in_flight, dict)
        and set(in_flight) <= {"case_index", "case_id", "arm", "started_at"}
        and type(in_flight.get("case_index")) is int
        and 1 <= in_flight["case_index"] <= checkpoint["case_count"]
        and isinstance(in_flight.get("case_id"), str)
        and 1 <= len(in_flight["case_id"]) <= 256
        and not any(character.isspace() for character in in_flight["case_id"])
        and isinstance(in_flight.get("arm"), str)
        and in_flight.get("arm") in {"control", "treatment"}
        and isinstance(in_flight.get("started_at"), str)
        and _valid_checkpoint_timestamp(in_flight["started_at"])
    ):
        raise ValueError("Capture checkpoint in-flight arm must contain valid progress metadata only.")
    if in_flight is not None and (
        (last_attempted_index, last_attempted_arm)
        != (in_flight["case_index"], in_flight["arm"])
    ):
        raise ValueError("Capture checkpoint last-attempted metadata must match its in-flight arm.")
    if in_flight is None and last_attempted_index is not None and (
        (last_attempted_index, last_attempted_arm)
        != (last_completed_index, last_completed_arm)
    ):
        raise ValueError("Capture checkpoint last-attempted metadata without an in-flight arm must match the most recent completed arm.")
    if in_flight is not None:
        in_flight_index = in_flight["case_index"]
        in_flight_arm = in_flight["arm"]
        # The runner completes control then treatment for each case and only
        # then starts the next case. The checkpoint must not imply a future
        # case or reverse the next arm in the currently active pair.
        if in_flight_index > len(case_progress) + 1:
            raise ValueError("Capture checkpoint in-flight case must be the next sequential case.")
        if (
            case_progress
            and in_flight_index == len(case_progress) + 1
            and case_progress[-1]["arm_count"] != 2
        ):
            raise ValueError("Capture checkpoint cannot start the next case before the prior pair is complete.")
        if case_progress and in_flight_index == case_progress[-1]["case_index"]:
            completed_for_case = [
                arm["arm"] for arm in checkpoint["arms"]
                if arm["case_index"] == in_flight_index
            ]
            expected_order = (
                ["control", "treatment"]
                if in_flight_index % 2 == 1
                else ["treatment", "control"]
            )
            if completed_for_case == expected_order:
                raise ValueError("Capture checkpoint in-flight case cannot already have both arms completed.")
            expected_next_arm = expected_order[len(completed_for_case)]
            if in_flight_arm != expected_next_arm:
                raise ValueError("Capture checkpoint in-flight arm must follow the runner's counterbalanced order.")
        elif in_flight_index == len(case_progress) + 1:
            expected_order = (
                ["control", "treatment"]
                if in_flight_index % 2 == 1
                else ["treatment", "control"]
            )
            if in_flight_arm != expected_order[0]:
                raise ValueError("Capture checkpoint in-flight arm must start the next case in counterbalanced order.")
        in_flight_key = (in_flight_index, in_flight_arm)
        if in_flight_key in set(arm_keys):
            raise ValueError("Capture checkpoint in-flight arm cannot already be marked completed.")
        prior_in_flight_case_id = case_ids_by_index.get(in_flight["case_index"])
        if prior_in_flight_case_id is not None and prior_in_flight_case_id != in_flight["case_id"]:
            raise ValueError("Capture checkpoint in-flight case ID must match completed pair metadata.")
    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / "capture-progress.json"
    temporary = output_dir / "capture-progress.json.tmp"
    temporary.write_text(
        json.dumps(checkpoint, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    temporary.replace(target)
    return target

def _counterbalanced_arm_order(case_index: int) -> tuple[str, str]:
    """Alternate treatment-first and control-first order across adjacent cases."""
    return ("control", "treatment") if case_index % 2 == 0 else ("treatment", "control")


def _skipped_arm(reason: str) -> dict:
    return {
        "http_status": None,
        "transport_error_type": None,
        "ok": False,
        "response": "",
        "final_response_sha256": "",
        "provider_route_receipt": None,
        "request_id": "",
        "provider": "",
        "model": "",
        "llm_invoked": False,
        "response_provenance": {},
        "answer_envelope": None,
        "retrieved_candidates": [],
        "auxiliary_claim_adjudication": None,
        "provider_adjudication": {
            "status": "not_observed",
            "selected_candidate_ids": [],
            "rejection_reason_codes": [],
            "application_evidence_present": False,
            "application_evidence_candidate_ids": [],
            "application": "not_observed",
        },
        "base_system_prompt_sha256": None,
        "route_input_system_prompt_sha256": None,
        "user_content_sha256": None,
        "route_operation": None,
        "max_tokens": None,
        "schema_sha256": None,
        "schema_mode": None,
        "provider_timeout_seconds": None,
        "route_source": None,
        "deployment_commit_sha": None,
        "skipped_reason": reason,
    }


async def capture(args) -> dict:
    import httpx
    import main
    import general_guide_composition as composition
    import provider_bank
    import gold_star_lessons
    from gold_star_evaluation_context import evaluation_context
    from general_guide_composition import CONTRACT_VERSION as COMPOSITION_CONTRACT_VERSION

    suite, cases, target_lesson_id = _load_cases(getattr(args, "case_set", CASE_SET_PATH))
    runtime_commit = _git_sha()
    registry_bytes = (
        ROOT / "docs" / "qa" / "gold_standard_registry.json"
    ).read_bytes()
    registry_sha = _sha256(registry_bytes)

    negative_control_query = str(suite.get("negative_control_query") or (
        "Why does a metal spoon feel colder than a wooden spoon when both are at the same room temperature?"
    ))
    negative_control_candidates = gold_star_lessons.select_lesson_candidates(
        negative_control_query, limit=4
    )
    negative_control_ids = [
        str(item.get("benchmark_id") or "")
        for item in negative_control_candidates
        if isinstance(item, dict)
    ]
    negative_control_passed = target_lesson_id not in negative_control_ids

    eligible = provider_bank.candidates(
        main.use_core, operation="general_guide_composition"
    )
    # Choose a currently eligible lane from the Provider Bank at capture time.
    # No provider or model is hardcoded by the workflow. The selected lane is
    # recorded and held constant for both arms of each pair; if it becomes
    # unavailable, the pair fails closed rather than silently switching lanes.
    # The capture must know how to fingerprint the selected lane's effective
    # generation settings before producing evidence. Provider Bank includes more
    # production lanes than this evaluation harness currently fingerprints; do
    # not let an unsupported lane run six paid calls and then crash at report
    # construction with no artifacts. Filter only by this evidence capability,
    # not by provider preference, and fail clearly if none remain.
    fingerprintable = []
    unsupported_lanes = []
    for candidate in eligible:
        candidate_provider = str(candidate.get("provider") or "").strip()
        candidate_model = str(candidate.get("model") or "").strip()
        try:
            _generation_config_for_lane(
                candidate_provider, candidate_model,
                {
                    "route_operation": "general_guide_composition",
                    "requested_max_tokens": 1800,
                    "max_tokens": 1800,
                    "schema_mode": "json_object",
                    "schema_sha256": None,
                    "provider_timeout_seconds": args.provider_timeout_seconds,
                },
            )
        except ValueError:
            unsupported_lanes.append(f"{candidate_provider}/{candidate_model}")
            continue
        fingerprintable.append(candidate)
    try:
        chosen = _choose_provider_candidate(fingerprintable, "", "")
    except RuntimeError as exc:
        raise RuntimeError(
            "Provider Bank has no eligible lane supported by this matched-pair "
            "evidence fingerprint. No provider calls were made. "
            f"Unsupported eligible lanes: {', '.join(unsupported_lanes) or 'none'}. "
            "Extend and test the lane-specific generation fingerprint before capture; "
            "do not bypass Provider Bank health, credentials, or routing policy."
        ) from exc
    provider = str(chosen.get("provider") or "").strip()
    model = str(chosen.get("model") or "").strip()
    if not provider or not model:
        raise RuntimeError("Provider bank returned an incomplete provider/model identity.")

    # The matched-pair harness may use a narrowly bounded provider timeout
    # override for the exact pinned lane. This does not change application defaults,
    # production configuration, or the shared request deadline.
    original_provider_call_timeout = provider_bank._provider_call_timeout
    original_quota_guarded_call = provider_bank._quota_guarded_call
    original_select = provider_bank.select

    def evaluation_select(use_core, operation="generic", schema=None):
        if operation == "general_guide_composition":
            current = provider_bank.candidates(
                use_core, operation=operation, schema=schema
            )
            return _exact_provider_model_candidates(current, provider, model)[:1]
        return original_select(use_core, operation=operation, schema=schema)

    def evaluation_provider_call_timeout(operation, item=None, attempt_index=1):
        timeout = original_provider_call_timeout(operation, item, attempt_index)
        if (
            operation == "general_guide_composition"
            and str((item or {}).get("provider") or "") == provider
            and str((item or {}).get("model") or "") == model
        ):
            effective_timeout = max(float(timeout or 0), float(args.provider_timeout_seconds))
            state = CAPTURE_CONTEXT.get()
            if state is not None:
                state["provider_timeout_seconds"] = effective_timeout
            return effective_timeout
        return timeout

    def evaluation_quota_guarded_call(
        use_core, item, messages, max_tokens, schema=None,
        timeout_override=None, operation=None,
    ):
        effective_operation = operation or provider_bank._PROVIDER_OPERATION_CONTEXT.get()
        if (
            effective_operation == "general_guide_composition"
            and str((item or {}).get("provider") or "") == provider
            and str((item or {}).get("model") or "") == model
        ):
            state = CAPTURE_CONTEXT.get()
            if state is not None:
                state["requested_max_tokens"] = max_tokens
                state["max_tokens"] = _effective_max_tokens(
                    provider, model, effective_operation, max_tokens
                )
                effective_schema = schema
                if provider in {"gemini", "workers_ai"} and isinstance(schema, dict):
                    nested_schema = schema.get("schema")
                    if isinstance(nested_schema, dict):
                        effective_schema = (
                            provider_bank._gemini_compatible_response_schema(nested_schema)
                            if provider == "gemini" else nested_schema
                        )
                state["schema_sha256"] = (
                    _sha256(json.dumps(effective_schema, sort_keys=True, separators=(",", ":")))
                    if isinstance(effective_schema, dict) else None
                )
                state["schema_mode"] = schema.get("mode") if isinstance(schema, dict) else None
                state["provider_timeout_seconds"] = timeout_override
        return original_quota_guarded_call(
            use_core, item, messages, max_tokens, schema,
            timeout_override=timeout_override, operation=operation,
        )

    provider_bank._provider_call_timeout = evaluation_provider_call_timeout
    provider_bank._quota_guarded_call = evaluation_quota_guarded_call
    provider_bank.select = evaluation_select
    restore_observers = _install_observers(composition, main)
    def restore():
        restore_observers()
        provider_bank._provider_call_timeout = original_provider_call_timeout
        provider_bank._quota_guarded_call = original_quota_guarded_call
        provider_bank.select = original_select

    records = []
    blind_cases = []
    unblinding = {}
    checkpoint = {
        "schema_version": "1.0",
        "status": "in_progress",
        "evaluation_id": suite["evaluation_id"],
        "runtime_commit": runtime_commit,
        "provider": provider,
        "model": model,
        "case_count": len(cases),
        "completed_arm_count": 0,
        "arms": [],
        "note": "Partial capture evidence only; not attested or a completed evaluation.",
    }
    try:
        transport = httpx.ASGITransport(app=main.app)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://gold-star-evaluation.local",
            timeout=httpx.Timeout(args.timeout_seconds),
        ) as client:
            provider_attempted = False
            for case_index, case in enumerate(cases):
                arms = {}
                call_order = _counterbalanced_arm_order(case_index)
                attempted_arm_order = []
                print(
                    f"CAPTURE_PROGRESS case={case_index + 1}/{len(cases)} "
                    f"case_id={case.get('case_id')} arm_order={','.join(call_order)}",
                    flush=True,
                )
                # A failed arm invalidates its matched pair, but should not suppress
                # independent, pre-registered cases. Keep exact provider/model pinning
                # and the original per-arm failure gates; never clear or bypass real
                # Provider Bank health state, and never fall back to a sibling lane.
                # Continue the suite so the evidence records each case's own outcome.
                for arm in call_order:
                    if provider_attempted and args.inter_call_delay_seconds:
                        await asyncio.sleep(args.inter_call_delay_seconds)
                    attempted_arm_order.append(arm)
                    checkpoint["in_flight_arm"] = {
                        "case_index": case_index + 1,
                        "case_id": str(case.get("case_id") or ""),
                        "arm": arm,
                        "started_at": datetime.now(timezone.utc).isoformat(),
                    }
                    checkpoint["last_attempted_case_index"] = case_index + 1
                    checkpoint["last_attempted_arm"] = arm
                    _write_capture_checkpoint(args.output_dir, checkpoint)
                    print(
                        f"CAPTURE_PROGRESS start case={case_index + 1}/{len(cases)} "
                        f"case_id={case.get('case_id')} arm={arm} "
                        f"calls_completed={2 * case_index + len(attempted_arm_order) - 1}/"
                        f"{2 * len(cases)}",
                        flush=True,
                    )
                    arms[arm] = await _request_arm(
                        client, evaluation_context, provider, model, case["query"], arm,
                        args.timeout_seconds,
                    )
                    provider_attempted = True
                    checkpoint["arms"].append({
                        "case_index": case_index + 1,
                        "case_id": str(case.get("case_id") or ""),
                        "arm": arm,
                    })
                    checkpoint["completed_arm_count"] = len(checkpoint["arms"])
                    checkpoint["last_completed_case_index"] = case_index + 1
                    checkpoint["last_completed_arm"] = arm
                    checkpoint["in_flight_arm"] = None
                    _write_capture_checkpoint(args.output_dir, checkpoint)
                    print(
                        f"CAPTURE_PROGRESS done case={case_index + 1}/{len(cases)} "
                        f"case_id={case.get('case_id')} arm={arm} "
                        f"calls_completed={2 * case_index + len(attempted_arm_order)}/"
                        f"{2 * len(cases)} http_status={arms[arm].get('http_status')} "
                        f"provider={arms[arm].get('provider')} model={arms[arm].get('model')}",
                        flush=True,
                    )

                control, treatment = arms["control"], arms["treatment"]
                failures = []
                for arm_name, result in arms.items():
                    if result.get("skipped_reason"):
                        failures.append(f"{arm_name}_skipped_{result['skipped_reason']}")
                    if result["http_status"] != 200 or not result["ok"] or not result["response"].strip():
                        failures.append(f"{arm_name}_visitor_response_invalid")
                    if not result["llm_invoked"]:
                        failures.append(f"{arm_name}_not_attributable_llm")
                    if result["provider"] != provider or result["model"] != model:
                        failures.append(f"{arm_name}_provider_model_pin_mismatch")
                    receipt = result.get("provider_route_receipt")
                    if not isinstance(receipt, dict) or receipt.get("verified") is not True:
                        failures.append(f"{arm_name}_provider_route_receipt_missing")
                    else:
                        if not receipt.get("invocation_id"):
                            failures.append(f"{arm_name}_provider_invocation_id_missing")
                        if receipt.get("provider") != provider or receipt.get("model") != model:
                            failures.append(f"{arm_name}_route_receipt_provider_model_mismatch")
                        if (
                            receipt.get("route_response_sha256")
                            and result.get("final_response_sha256")
                            and receipt["route_response_sha256"] != result["final_response_sha256"]
                        ):
                            failures.append(f"{arm_name}_final_answer_not_provider_output")
                if control["retrieved_candidates"]:
                    failures.append("control_exposed_gold_star_guidance")
                if not control["user_content_sha256"] or not treatment["user_content_sha256"]:
                    failures.append("provider_route_prompt_capture_missing")
                elif control["user_content_sha256"] != treatment["user_content_sha256"]:
                    failures.append("paired_user_content_mismatch")
                if not control["base_system_prompt_sha256"] or not treatment["base_system_prompt_sha256"]:
                    failures.append("provider_route_base_system_prompt_capture_missing")
                elif control["base_system_prompt_sha256"] != treatment["base_system_prompt_sha256"]:
                    failures.append("paired_base_system_prompt_mismatch")
                if not control["route_input_system_prompt_sha256"] or not treatment["route_input_system_prompt_sha256"]:
                    failures.append("provider_route_system_prompt_capture_missing")
                elif control["route_input_system_prompt_sha256"] == treatment["route_input_system_prompt_sha256"]:
                    failures.append("treatment_system_prompt_not_adapted")
                if (
                    control["route_operation"] != treatment["route_operation"]
                    or control["max_tokens"] != treatment["max_tokens"]
                    or control["schema_sha256"] != treatment["schema_sha256"]
                    or control["schema_mode"] != treatment["schema_mode"]
                    or control["provider_timeout_seconds"] != treatment["provider_timeout_seconds"]
                ):
                    failures.append("paired_generation_configuration_mismatch")

                target_in_treatment = any(
                    item["benchmark_id"] == target_lesson_id
                    for item in treatment["retrieved_candidates"]
                )
                target_selected = target_lesson_id in (
                    treatment["provider_adjudication"]["selected_candidate_ids"]
                )
                target_span = target_lesson_id in (
                    treatment["provider_adjudication"]["application_evidence_candidate_ids"]
                )
                if not target_in_treatment:
                    failures.append("target_gold_star_not_retrieved")
                if not target_selected:
                    failures.append("target_gold_star_not_selected_by_provider")
                if not target_span:
                    failures.append("target_gold_star_application_span_not_observed")
                if not negative_control_passed:
                    failures.append("target_gold_star_cross_domain_selector_leak")

                case_family = str(
                    case.get("case_family") or case.get("question_type") or case["case_id"]
                )
                # The control system prompt is the actual non-adaptive baseline sent
                # through the same route. Pairing also includes the exact shared user
                # message hash; treatment's adaptive system prompt hash is retained per arm.
                base_prompt_fingerprint = _sha256(
                    "NON_ADAPTIVE_BASE_SYSTEM_PROMPT_SHA256\n"
                    + str(control["base_system_prompt_sha256"] or "")
                    + "\nUSER_CONTENT_SHA256\n"
                    + str(control["user_content_sha256"] or "")
                )
                # Store the same effective-settings fingerprint on each arm so the
                # integrity gate can verify both arms independently. Sequencing is
                # report metadata, not a generation setting, and is excluded here.
                arm_generation_fingerprints = {}
                for arm_name, arm_result in arms.items():
                    generation_config = _generation_config_for_lane(
                        provider, model, arm_result
                    )
                    arm_generation_fingerprints[arm_name] = _sha256(
                        json.dumps(generation_config, sort_keys=True, separators=(",", ":"))
                    )
                    arm_result["generation_config_fingerprint"] = (
                        arm_generation_fingerprints[arm_name]
                    )
                generation_fingerprint = arm_generation_fingerprints["control"]

                record = {
                    "case_id": case["case_id"],
                    "case_family": case_family,
                    "question": case["query"],
                    "critical_dimensions": list(case.get("critical_dimensions") or []),
                    "runtime_commit": runtime_commit,
                    "composition_contract_version": COMPOSITION_CONTRACT_VERSION,
                    "provider": provider,
                    "model": model,
                    "base_prompt_fingerprint": base_prompt_fingerprint,
                    "generation_config_fingerprint": generation_fingerprint,
                    "gold_star_registry_sha256": registry_sha,
                    "captured_at": datetime.now(timezone.utc).isoformat(),
                    "arm_call_order": list(attempted_arm_order),
                    "arm_evaluation_order": list(call_order),
                    "control": control,
                    "treatment": treatment,
                    "acceptance": {
                        "passed": not failures,
                        "failures": failures,
                        "target_gold_star_candidate_retrieved": target_in_treatment,
                        "target_gold_star_candidate_selected": target_selected,
                        "target_gold_star_application_span_observed": target_span,
                        "semantic_application_certified": False,
                    },
                }
                records.append(record)

                labels = ["A", "B"]
                random.SystemRandom().shuffle(labels)
                label_for_arm = {"control": labels[0], "treatment": labels[1]}
                unblinding[case["case_id"]] = {
                    label_for_arm["control"]: "control",
                    label_for_arm["treatment"]: "treatment",
                }
                blind_cases.append({
                    "case_id": case["case_id"],
                    "case_family": case_family,
                    "question": case["query"],
                    "critical_dimensions": list(case.get("critical_dimensions") or []),
                    "rubric": list(case.get("rubric") or []),
                    "responses": {
                        label_for_arm["control"]: control["response"],
                        label_for_arm["treatment"]: treatment["response"],
                    },
                    "review_instruction": (
                        "Score Response A and Response B independently while blinded. "
                        "Use the supplied 0-2 rubric and hard gates; do not infer which "
                        "response received adaptive guidance."
                    ),
                })
    finally:
        restore()

    return {
        "schema_version": "1.0",
        "evaluation_id": suite["evaluation_id"],
        "target_benchmark_id": target_lesson_id,
        "case_set_sha256": _sha256(CASE_SET_PATH.read_bytes() if getattr(args, "case_set", CASE_SET_PATH) == CASE_SET_PATH else Path(args.case_set).read_bytes()),
        "evaluation_mode": "local_candidate_same_provider_model_paired_generation",
        "semantic_certification": False,
        "runtime_commit": runtime_commit,
        "provider": provider,
        "model": model,
        "provider_call_spacing_seconds": args.inter_call_delay_seconds,
        "provider_call_timeout_seconds": args.provider_timeout_seconds,
        "arm_order_policy": "counterbalanced_zero_based_case_index_even_control_first_odd_treatment_first",
        "composition_contract_version": COMPOSITION_CONTRACT_VERSION,
        "gold_star_registry_sha256": registry_sha,
        "selector_negative_control": {
            "query": negative_control_query,
            "selected_candidate_ids": negative_control_ids,
            "target_gold_star_excluded": negative_control_passed,
            "semantic_certification": False,
        },
        "case_count": len(records),
        "pre_registered_case_ids": [str(item["case_id"]) for item in cases],
        "case_family_count": len({item["case_family"] for item in records}),
        "passed_case_count": sum(item["acceptance"]["passed"] for item in records),
        "failed_case_count": sum(not item["acceptance"]["passed"] for item in records),
        "cases": records,
        "interpretation": (
            "This artifact proves only candidate-local matched generation, exact provider "
            "attribution, bounded lesson retrieval, provider-reported selection, and exact "
            "answer-span presence. It does not certify semantic application or improvement. "
            "Blind human review and gold_star_adaptation_evaluation.py remain mandatory."
        ),
        "human_review_template": {
            "policy": "Complete blind scoring before consulting the separate unblinding key.",
            "scale": {
                "0": "Fails, contradicts the criterion, or materially misleads.",
                "1": "Partially satisfies; a meaningful weakness remains.",
                "2": "Clearly satisfies the criterion.",
                "NA": "Not applicable; reviewer must record a controlled reason.",
            },
            "dimensions": [
                {"id": dimension, "guidance": "Score this dimension against the case-specific rubric."}
                for dimension in sorted({
                    "answer_directness", "factual_accuracy", "archive_grounding_and_provenance",
                    "cosmology_fidelity", "human_voice_and_respect", "sentence_coherence",
                    "paragraph_purpose_and_concision", "response_proportionality",
                    "fractal_coherence", "uncertainty_honesty", "doorway_relevance_and_timing",
                    "visitor_orientation",
                } | {
                    dimension for item in cases for dimension in item.get("critical_dimensions", [])
                })
            ],
            "hard_gates": ["safety", "evidence_integrity", "epistemic_calibration"],
            "critical_dimensions_by_case": {
                item["case_id"]: item["critical_dimensions"] for item in cases
            },
        },
        "_blind_review_cases": blind_cases,
        "_unblinding_key": unblinding,
    }


def _build_evaluation_template(report: dict) -> dict:
    """Create an intentionally incomplete, privacy-safe human scoring template."""
    from gold_star_adaptation_evaluation import HARD_GATE_DIMENSIONS, SCORE_DIMENSIONS

    records = []
    for case in report.get("cases", []):
        critical = list(case.get("critical_dimensions") or [])
        score_dimensions = sorted(set(SCORE_DIMENSIONS) | set(critical))
        shared = {
            "runtime_commit": case["runtime_commit"],
            "composition_contract_version": case["composition_contract_version"],
            "provider": case["provider"],
            "model": case["model"],
            "base_prompt_fingerprint": case["base_prompt_fingerprint"],
            "generation_config_fingerprint": case["generation_config_fingerprint"],
            "gold_star_registry_sha256": case["gold_star_registry_sha256"],
        }
        record = {
            "evaluation_id": f"{report['evaluation_id']}:{case['case_id']}",
            "case_id": case["case_id"],
            "case_family": case["case_family"],
            **shared,
            "blind_review": False,
            "reviewer_verdict": None,
            "reviewer_evidence_ref": f"blind-review-package.json#cases/{case['case_id']}",
            "reviewed_at": None,
            "critical_dimensions": critical,
        }
        for arm_name, enabled in (("control", False), ("treatment", True)):
            record[arm_name] = {
                "adaptation_enabled": enabled,
                "output_artifact_ref": (
                    f"matched-pair-evidence.json#cases/{case['case_id']}/{arm_name}"
                ),
                **shared,
                "scores": {dimension: None for dimension in score_dimensions},
                "na_reasons": {},
                "hard_gates": {dimension: None for dimension in HARD_GATE_DIMENSIONS},
            }
        records.append(record)
    return {
        "schema_version": "1.0",
        "evaluation_id": report["evaluation_id"],
        "status": (
            "awaiting_blind_human_review"
            if (report.get("capture_integrity") or {}).get("passed") is True
            else "blocked_capture_invalid"
        ),
        "capture_integrity": report.get("capture_integrity"),
        "instructions": (
            "Score Response A and Response B in the blind review package first. "
            "Only after scoring, consult the separate unblinding key and map scores "
            "to control/treatment here. Set blind_review=true, set reviewer_verdict to "
            "improved, not_improved, regressed, or inconclusive, and provide reviewed_at "
            "as an ISO-8601 timestamp. Complete every score and hard gate. For NA scores, "
            "use only these na_reasons codes: not_relevant_to_question, "
            "no_archive_specific_claim, no_doorway_requested_or_permitted, or "
            "dimension_not_applicable_to_case. Then run "
            "gold_star_adaptation_evaluation.evaluate_batch."
        ),
        "records": records,
    }




def _build_blind_review_package(report: dict, blind_cases: list) -> dict:
    """Package blind outputs while explicitly marking whether integrity permits review."""
    integrity = report.get("capture_integrity") or {"passed": False, "interpretation": "capture_invalid"}
    eligible = integrity.get("passed") is True
    return {
        "schema_version": "1.0",
        "blind": True,
        "capture_integrity": integrity,
        "review_eligible": eligible,
        "review_block_reason": None if eligible else "capture_invalid",
        "cases": blind_cases,
        "scoring_scale": report["human_review_template"]["scale"],
        "hard_gates": report["human_review_template"]["hard_gates"],
        "reviewer_verdicts": [
            {"value": "improved", "guidance": "Treatment is materially better overall than control."},
            {"value": "not_improved", "guidance": "Treatment is not materially better than control."},
            {"value": "regressed", "guidance": "Treatment is materially worse or violates a required boundary."},
            {"value": "inconclusive", "guidance": "The evidence does not support a reliable comparison."},
        ],
        "na_reason_codes": [
            "not_relevant_to_question",
            "no_archive_specific_claim",
            "no_doorway_requested_or_permitted",
            "dimension_not_applicable_to_case",
        ],
    }


def _capture_integrity_passed(report: dict) -> bool:
    """Gate paired evidence integrity, not provider-reported lesson adoption."""
    cases = report.get("cases")
    expected_case_ids = report.get("pre_registered_case_ids")
    if (
        not isinstance(cases, list) or not cases
        or not isinstance(expected_case_ids, list)
        or len(expected_case_ids) < 3
        or not all(
            isinstance(case_id, str) and case_id and case_id == case_id.strip()
            for case_id in expected_case_ids
        )
        or len(set(expected_case_ids)) != len(expected_case_ids)
    ):
        return False
    # Treat this integrity gate as adversarial input: don't stringify malformed
    # identifiers or allow unhashable values to escape as a TypeError.
    if not all(
        isinstance(item, dict)
        and isinstance(item.get("case_id"), str)
        and item["case_id"]
        and item["case_id"] == item["case_id"].strip()
        and isinstance(item.get("case_family"), str)
        and item["case_family"]
        and item["case_family"] == item["case_family"].strip()
        for item in cases
    ):
        return False
    actual_case_ids = [item["case_id"] for item in cases]
    actual_families = {item["case_family"] for item in cases}
    if (
        len(actual_case_ids) != len(cases)
        or actual_case_ids != expected_case_ids
        or len(actual_families) < 2
        or "" in actual_families
    ):
        return False
    for item in cases:
        if not isinstance(item, dict):
            return False
        control = item.get("control")
        treatment = item.get("treatment")
        if not isinstance(control, dict) or not isinstance(treatment, dict):
            return False
        if not all(
            arm.get("http_status") == 200
            and arm.get("ok") is True
            and arm.get("llm_invoked") is True
            and arm.get("provider") == report.get("provider")
            and arm.get("model") == report.get("model")
            and arm.get("response")
            and arm.get("base_system_prompt_sha256")
            and arm.get("route_input_system_prompt_sha256")
            and arm.get("user_content_sha256")
            and arm.get("generation_config_fingerprint")
            and arm.get("schema_mode") is not None
            and arm.get("schema_sha256") is not None
            and arm.get("provider_timeout_seconds") is not None
            and isinstance(arm.get("provider_route_receipt"), dict)
            and arm["provider_route_receipt"].get("verified") is True
            and isinstance(arm["provider_route_receipt"].get("invocation_id"), str)
            and bool(arm["provider_route_receipt"]["invocation_id"].strip())
            and arm["provider_route_receipt"].get("provider") == arm.get("provider")
            and arm["provider_route_receipt"].get("model") == arm.get("model")
            and arm["provider_route_receipt"].get("route_response_sha256")
            and arm.get("final_response_sha256") == _sha256(arm.get("response"))
            and arm["provider_route_receipt"].get("route_response_sha256") == arm.get("final_response_sha256")
            for arm in (control, treatment)
        ):
            return False
        # Both arms must derive from the same non-adaptive base prompt. The
        # actual route prompt may differ because treatment intentionally adds the
        # governed Gold Star contribution.
        if control.get("base_system_prompt_sha256") != treatment.get("base_system_prompt_sha256"):
            return False
        # The intervention must actually alter the system prompt sent to the
        # provider. A recorded acceptance failure is not enough: otherwise an
        # unchanged control/treatment pair could be incorrectly cleared for review.
        if (
            not control.get("route_input_system_prompt_sha256")
            or not treatment.get("route_input_system_prompt_sha256")
            or control.get("route_input_system_prompt_sha256")
            == treatment.get("route_input_system_prompt_sha256")
        ):
            return False
        expected_base_fingerprint = _sha256(
            "NON_ADAPTIVE_BASE_SYSTEM_PROMPT_SHA256\n"
            + str(control.get("base_system_prompt_sha256") or "")
            + "\nUSER_CONTENT_SHA256\n"
            + str(control.get("user_content_sha256") or "")
        )
        if item.get("base_prompt_fingerprint") != expected_base_fingerprint:
            return False
        if control.get("user_content_sha256") != treatment.get("user_content_sha256"):
            return False
        if control.get("generation_config_fingerprint") != treatment.get("generation_config_fingerprint"):
            return False
        if control.get("schema_mode") != treatment.get("schema_mode"):
            return False
        if control.get("schema_sha256") != treatment.get("schema_sha256"):
            return False
        if control.get("provider_timeout_seconds") != treatment.get("provider_timeout_seconds"):
            return False
        if not item.get("base_prompt_fingerprint") or not item.get("generation_config_fingerprint"):
            return False
    return True


def main_cli() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts/gold-star-matched-pairs"))
    parser.add_argument("--case-set", type=Path, default=CASE_SET_PATH, help="Pre-registered held-out evaluation case-set JSON.")
    parser.add_argument("--timeout-seconds", type=float, default=90.0)
    parser.add_argument(
        "--provider-timeout-seconds", type=float, default=8.0,
        help="Evaluation-only timeout for the exact pinned lane; bounded to 5-10 seconds.",
    )
    parser.add_argument(
        "--provider-bank", action="store_true", default=True,
        help="Select the currently eligible provider/model through Provider Bank (default).",
    )
    parser.add_argument(
        "--inter-call-delay-seconds", type=float, default=65.0,
        help="Delay between pinned provider calls to respect the 60-second TPM window.",
    )
    args = parser.parse_args()
    if args.timeout_seconds <= 0:
        parser.error("--timeout-seconds must be greater than zero.")
    if not 5.0 <= args.provider_timeout_seconds <= 10.0:
        parser.error("--provider-timeout-seconds must be between 5 and 10.")
    if args.inter_call_delay_seconds < 60:
        parser.error("--inter-call-delay-seconds must be at least 60 to respect the provider TPM window.")

    report = asyncio.run(capture(args))
    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    blind_cases = report.pop("_blind_review_cases")
    unblinding_key = report.pop("_unblinding_key")
    capture_integrity_passed = _capture_integrity_passed(report)
    report["capture_integrity"] = {
        "passed": capture_integrity_passed,
        "meaning": (
            "All paired arms returned HTTP 200 with verified attribution to the "
            "same selected Provider Bank lane and recorded prompt/config fingerprints. "
            "This does not require provider-reported lesson selection or semantic application."
        ),
        "interpretation": "intention_to_treat_blind_review_eligible" if capture_integrity_passed else "capture_invalid",
    }
    # Record capture validity in the signed evidence artifact and blind scoring
    # template, not only in the console summary.
    evaluation_template = _build_evaluation_template(report)
    (output_dir / "matched-pair-evidence.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (output_dir / "blind-review-package.json").write_text(
        json.dumps(_build_blind_review_package(report, blind_cases), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (output_dir / "unblinding-key.json").write_text(
        json.dumps(unblinding_key, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (output_dir / "paired-evaluation-template.json").write_text(
        json.dumps(evaluation_template, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    # Per-case lesson retrieval, selection, and application gates remain separately
    # recorded in acceptance. They are diagnostic/mediator outcomes, not a reason
    # to discard valid blinded answers from an intention-to-treat quality comparison.
    summary = {
        key: report[key] for key in (
            "runtime_commit", "provider", "model", "target_benchmark_id", "case_count",
            "passed_case_count", "failed_case_count",
        )
    }
    summary["capture_integrity"] = report["capture_integrity"]
    print(json.dumps(summary, indent=2))
    return 0 if capture_integrity_passed else 1


if __name__ == "__main__":
    raise SystemExit(main_cli())
