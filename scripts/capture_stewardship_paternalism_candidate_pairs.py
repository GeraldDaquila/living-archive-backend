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
    if not isinstance(cases, list) or len(cases) != 8:
        raise RuntimeError("Candidate capture requires exactly eight pre-registered cases.")
    if len({item.get("case_family") for item in cases if isinstance(item, dict)}) != 8:
        raise RuntimeError("Candidate capture requires eight distinct scenario families.")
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
    return build_evaluation_only_contribution(
        candidate,
        query=query,
        case_id=str(case.get("case_id") or ""),
        arm="treatment",
    )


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


def main() -> int:
    suite, candidate, cases = _load_candidate_and_cases()
    original_case_set_path = capture_harness.CASE_SET_PATH
    original_loader = capture_harness._load_cases
    original_installer = capture_harness._install_observers
    capture_harness.CASE_SET_PATH = CASE_SET_PATH
    capture_harness._load_cases = lambda _path=CASE_SET_PATH: (
        suite, cases, CANDIDATE_ID
    )
    capture_harness._install_observers = lambda composition, main_module: (
        _install_candidate_observers(composition, main_module, candidate, cases)
    )
    try:
        return capture_harness.main_cli()
    finally:
        capture_harness.CASE_SET_PATH = original_case_set_path
        capture_harness._load_cases = original_loader
        capture_harness._install_observers = original_installer


if __name__ == "__main__":
    raise SystemExit(main())
