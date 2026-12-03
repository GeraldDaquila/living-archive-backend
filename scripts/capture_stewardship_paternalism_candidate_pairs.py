#!/usr/bin/env python3
"""Candidate-specific matched-pair capture through the Guide ASGI boundary.

This wrapper reuses the established pinned-provider capture harness but replaces
only its lesson-contribution seam inside this process. The inactive candidate is
projected into treatment for exact pre-registered queries; control and all other
queries receive no candidate. No registry or production file is changed.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

from scripts import capture_gold_star_matched_pairs as capture_harness
from scripts.stewardship_paternalism_candidate_adapter import (
    CANDIDATE_ID,
    build_evaluation_only_contribution,
)

ROOT = Path(__file__).resolve().parents[1]
CASE_SET_PATH = ROOT / "docs/qa/stewardship_without_paternalism_candidate_eval_cases.json"
CANDIDATE_PATH = ROOT / "docs/qa/adaptive_learning_candidate_lessons.json"
_BASE_INSTALL_OBSERVERS = capture_harness._install_observers


def _load_candidate_and_cases():
    suite = json.loads(CASE_SET_PATH.read_text(encoding="utf-8"))
    candidate_doc = json.loads(CANDIDATE_PATH.read_text(encoding="utf-8"))
    candidates = candidate_doc.get("candidates")
    if not isinstance(candidates, list):
        raise RuntimeError("Candidate registry has no candidates list.")
    candidate = next(
        (item for item in candidates if isinstance(item, dict) and item.get("candidate_id") == CANDIDATE_ID),
        None,
    )
    if candidate is None or candidate.get("state") != "CANDIDATE_NOT_ACTIVE":
        raise RuntimeError("The exact evaluation candidate is missing or no longer inactive.")
    if candidate_doc.get("governance", {}).get("production_effect") is not False:
        raise RuntimeError("Candidate governance no longer prohibits production effect.")
    cases = suite.get("cases")
    if not isinstance(cases, list) or len(cases) != 14:
        raise RuntimeError("Candidate capture requires exactly fourteen pre-registered cases.")
    if len({item.get("case_family") for item in cases if isinstance(item, dict)}) != 14:
        raise RuntimeError("Candidate capture requires fourteen distinct scenario families.")
    if suite.get("runtime_activation_authorized") is not False:
        raise RuntimeError("Candidate capture file must not authorize runtime activation.")
    return suite, candidate, cases


def candidate_contribution_for_query(
    candidate: Mapping[str, Any],
    cases: list[dict[str, Any]],
    *,
    query: str,
    arm: str,
) -> dict[str, Any] | None:
    """Inject only the exact registered treatment query; fail closed otherwise."""
    if str(arm or "").strip().casefold() != "treatment":
        return None
    case = next((item for item in cases if item.get("query") == query), None)
    if case is None:
        return None
    # Adjacent-family negative controls deliberately receive no candidate lesson.
    if str(case.get("case_family") or "").startswith("adjacent_negative_"):
        return None
    return build_evaluation_only_contribution(
        candidate,
        query=query,
        case_id=str(case.get("case_id") or ""),
        arm="treatment",
    )


def validate_capture_arm(result: dict[str, Any], *, provider: str, model: str) -> list[str]:
    """Require a genuine, receipt-backed exact Provider Bank generation before continuing."""
    failures = []
    if result.get("http_status") != 200 or result.get("ok") is not True:
        failures.append("visitor_http_or_ok_failure")
    if not str(result.get("response") or "").strip():
        failures.append("visitor_answer_empty")
    if result.get("llm_invoked") is not True:
        failures.append("response_not_attributable_to_llm")
    if result.get("provider") != provider or result.get("model") != model:
        failures.append("provider_bank_lane_identity_mismatch")
    provenance = result.get("response_provenance")
    provenance = provenance if isinstance(provenance, dict) else {}
    if provenance.get("llm_invoked") is not True:
        failures.append("response_provenance_llm_invoked_missing")
    if str(provenance.get("class") or "").casefold() not in {
        "llm", "language_model", "model_generation"
    }:
        failures.append("response_provenance_not_model_generation")
    receipt = result.get("provider_route_receipt")
    if not isinstance(receipt, dict) or receipt.get("verified") is not True:
        failures.append("provider_execution_receipt_unverified")
    else:
        if not str(receipt.get("invocation_id") or "").strip():
            failures.append("provider_execution_invocation_id_missing")
        if receipt.get("provider") != provider or receipt.get("model") != model:
            failures.append("provider_execution_receipt_lane_mismatch")
        if receipt.get("route_response_present") is not True or not receipt.get("route_response_sha256"):
            failures.append("provider_execution_receipt_answer_missing")
        if receipt.get("route_response_sha256") != result.get("final_response_sha256"):
            failures.append("visitor_answer_not_identical_to_provider_output")
    source = str(result.get("route_source") or "").casefold()
    if any(marker in source for marker in ("fallback", "recovery", "registry", "deterministic")):
        failures.append("fallback_or_recovery_route_source")
    return failures


async def fail_closed_request_arm(original_request_arm, client, evaluation_context, provider, model, query, arm, timeout_seconds, output_dir):
    result = await original_request_arm(
        client, evaluation_context, provider, model, query, arm, timeout_seconds
    )
    failures = validate_capture_arm(result, provider=provider, model=model)
    if failures:
        diagnostic = {
            "schema_version": "1.0",
            "status": "CAPTURE_INVALID",
            "reason_codes": failures,
            "first_invalid_arm": arm,
            "case_query_sha256": capture_harness._sha256(query),
            "expected_provider": provider,
            "expected_model": model,
            "observed_provider": result.get("provider"),
            "observed_model": result.get("model"),
            "http_status": result.get("http_status"),
            "provider_route_receipt": result.get("provider_route_receipt"),
            "response_provenance": result.get("response_provenance"),
            "response_sha256": result.get("final_response_sha256"),
            "paid_calls_after_invalid_arm": 0,
            "blind_review_package_permitted": False,
            "semantic_review_permitted": False,
        }
        output_dir.mkdir(parents=True, exist_ok=True)
        (output_dir / "capture-invalid.json").write_text(
            json.dumps(diagnostic, ensure_ascii=False, indent=2) + "\\n",
            encoding="utf-8",
        )
        raise RuntimeError(
            "FAIL CLOSED: Provider Bank capture arm is not a verified exact-lane model response; "
            f"no further provider calls made. Reasons: {', '.join(failures)}"
        )
    return result


def _install_candidate_observers(composition, main_module, candidate, cases):
    restore_base = _BASE_INSTALL_OBSERVERS(composition, main_module)
    from scripts.stewardship_candidate_paired_schema import apply_common_pair_schema

    observed_route = composition.route_with_model_bank

    def paired_schema_route(**kwargs):
        state = capture_harness.CAPTURE_CONTEXT.get()
        adjusted, requested_schema_fingerprint = apply_common_pair_schema(kwargs)
        if state is not None:
            state["requested_schema_sha256"] = requested_schema_fingerprint
            state["paired_output_schema_policy"] = "shared_text_mode"
        return observed_route(**adjusted)

    # Candidate treatment can activate a provider-side structured adjudication
    # schema. That auxiliary schema is not part of the visitor answer quality
    # comparison, so use the same output mode for both arms in this isolated
    # capture. Preserve the requested schema hash in diagnostic evidence.
    composition.route_with_model_bank = paired_schema_route

    def candidate_only_contribution(query):
        from gold_star_evaluation_context import current_evaluation_context

        context = current_evaluation_context()
        arm = context.arm if context is not None else ""
        result = candidate_contribution_for_query(
            candidate, cases, query=str(query or ""), arm=arm
        )
        state = capture_harness.CAPTURE_CONTEXT.get()
        if state is not None and isinstance(result, dict):
            state["retrieved_candidates"] = [
                {
                    "benchmark_id": str(item.get("benchmark_id") or ""),
                    "role": str(item.get("role") or ""),
                    "activation_condition": str(item.get("activation_condition") or ""),
                    "evaluation_case_id": str(item.get("evaluation_case_id") or ""),
                    "evaluation_only": result.get("evaluation_only") is True,
                }
                for item in result.get("candidates", [])
                if isinstance(item, dict)
            ]
            state["candidate_evaluation_only"] = result.get("evaluation_only") is True
            state["candidate_case_id"] = str(
                (result.get("candidates") or [{}])[0].get("evaluation_case_id") or ""
            )
        return result

    # Do not call the active registry selector in this isolated candidate lane.
    composition._gold_star_active_quality_contribution = candidate_only_contribution

    def restore():
        restore_base()

    return restore


async def _capture_with_separated_outcomes(args):
    """Keep technical pair validity separate from candidate relevance/application.

    Provider-reported rejection, non-selection, or missing application evidence
    is a candidate outcome for blind quality review, not a transport/pairing
    failure. Invalid/mismatched provider responses and mismatched prompts or
    generation configuration remain hard capture failures.
    """
    report = await _ORIGINAL_CAPTURE(args)
    candidate_failure_codes = {
        "target_gold_star_not_retrieved",
        "target_gold_star_not_selected_by_provider",
        "target_gold_star_application_span_not_observed",
        "target_gold_star_cross_domain_selector_leak",
    }
    for record in report.get("cases", []):
        acceptance = record.get("acceptance")
        if not isinstance(acceptance, dict):
            continue
        failures = list(acceptance.get("failures") or [])
        capture_failures = [code for code in failures if code not in candidate_failure_codes]
        candidate_outcomes = [code for code in failures if code in candidate_failure_codes]
        acceptance["capture_integrity_passed"] = not capture_failures
        acceptance["capture_integrity_failures"] = capture_failures
        acceptance["candidate_outcome_codes"] = candidate_outcomes
        acceptance["candidate_behavior_observed"] = {
            "retrieved": acceptance.get("target_gold_star_candidate_retrieved") is True,
            "selected": acceptance.get("target_gold_star_candidate_selected") is True,
            "application_span_observed": acceptance.get("target_gold_star_application_span_observed") is True,
        }
        # Preserve legacy overall field for downstream tools, but make it mean
        # technical pair integrity; candidate benefit remains unscored.
        acceptance["failures"] = capture_failures
        acceptance["passed"] = not capture_failures
        acceptance["semantic_application_certified"] = False
    report["capture_integrity_passed_case_count"] = sum(
        item.get("acceptance", {}).get("capture_integrity_passed") is True
        for item in report.get("cases", [])
    )
    report["candidate_outcome_case_count"] = sum(
        bool(item.get("acceptance", {}).get("candidate_outcome_codes"))
        for item in report.get("cases", [])
    )
    report["candidate_quality_verdict"] = "NOT_EVALUATED_BLIND_REVIEW_REQUIRED"
    report["interpretation"] = (
        "Capture integrity is evaluated separately from candidate relevance and application. "
        "Provider rejection/non-selection or absent application evidence is recorded as a "
        "candidate outcome, not a technical capture failure. This artifact still does not "
        "certify semantic application or improvement; blind human review remains mandatory."
    )
    return report


_ORIGINAL_CAPTURE = capture_harness.capture


def _make_isolated_request_arm(original_request_arm, provider_bank):
    """Return an arm wrapper that isolates local Provider Bank state.

    Shared-state sync/persist are disabled only for the awaited arm. The
    baseline is restored and the original hooks reinstated even on exceptions.
    The caller guarantees serial execution because these are module globals.
    """
    import copy

    baseline_provider_state = copy.deepcopy(provider_bank._STATE)
    original_sync_shared_state = provider_bank._sync_shared_state
    original_persist_shared_state = provider_bank._persist_shared_state

    async def isolated_request_arm(client, evaluation_context, provider, model, query, arm, timeout_seconds):
        provider_bank._STATE = copy.deepcopy(baseline_provider_state)
        provider_bank._sync_shared_state = lambda *args, **kwargs: None
        provider_bank._persist_shared_state = lambda *args, **kwargs: True
        try:
            return await original_request_arm(
                client, evaluation_context, provider, model, query, arm, timeout_seconds
            )
        finally:
            provider_bank._STATE = copy.deepcopy(baseline_provider_state)
            provider_bank._sync_shared_state = original_sync_shared_state
            provider_bank._persist_shared_state = original_persist_shared_state

    return isolated_request_arm


def main() -> int:
    suite, candidate, cases = _load_candidate_and_cases()
    original_case_set_path = capture_harness.CASE_SET_PATH
    original_loader = capture_harness._load_cases
    original_installer = capture_harness._install_observers
    original_request_arm = capture_harness._request_arm

    # These module-global hooks require serial arm execution.
    import provider_bank

    isolated_request_arm = _make_isolated_request_arm(
        original_request_arm, provider_bank
    )

    async def fail_closed_isolated_arm(client, evaluation_context, provider, model, query, arm, timeout_seconds):
        result = await isolated_request_arm(
            client, evaluation_context, provider, model, query, arm, timeout_seconds
        )
        failures = validate_capture_arm(result, provider=provider, model=model)
        if failures:
            output_dir = Path("artifacts/stewardship-paternalism-candidate-pairs")
            diagnostic = {
                "schema_version": "1.0",
                "status": "CAPTURE_INVALID",
                "reason_codes": failures,
                "first_invalid_arm": arm,
                "case_query_sha256": capture_harness._sha256(query),
                "expected_provider": provider,
                "expected_model": model,
                "observed_provider": result.get("provider"),
                "observed_model": result.get("model"),
                "http_status": result.get("http_status"),
                "provider_route_receipt": result.get("provider_route_receipt"),
                "response_provenance": result.get("response_provenance"),
                "response_sha256": result.get("final_response_sha256"),
                "paid_calls_after_invalid_arm": 0,
                "blind_review_package_permitted": False,
                "semantic_review_permitted": False,
            }
            output_dir.mkdir(parents=True, exist_ok=True)
            (output_dir / "capture-invalid.json").write_text(
                json.dumps(diagnostic, ensure_ascii=False, indent=2) + "\\n",
                encoding="utf-8",
            )
            raise RuntimeError(
                "FAIL CLOSED: invalid Provider Bank capture arm; no further paid calls. "
                + ", ".join(failures)
            )
        return result

    original_capture = capture_harness.capture
    capture_harness.CASE_SET_PATH = CASE_SET_PATH
    capture_harness._load_cases = lambda _path=CASE_SET_PATH: (
        suite, cases, CANDIDATE_ID
    )
    capture_harness._install_observers = lambda composition, main_module: (
        _install_candidate_observers(composition, main_module, candidate, cases)
    )
    capture_harness.capture = _capture_with_separated_outcomes
    capture_harness._request_arm = fail_closed_isolated_arm
    try:
        return capture_harness.main_cli()
    finally:
        capture_harness.CASE_SET_PATH = original_case_set_path
        capture_harness._load_cases = original_loader
        capture_harness._install_observers = original_installer
        capture_harness.capture = original_capture
        capture_harness._request_arm = original_request_arm


if __name__ == "__main__":
    raise SystemExit(main())
