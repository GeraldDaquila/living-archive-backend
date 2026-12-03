#!/usr/bin/env python3
"""Isolated matched-pair capture for the Dec 3 responsible-intervention heldouts.

The 13 proposed scenarios are normalized into the existing capture harness schema.
Only treatment queries receive the inactive candidate's evaluation-only contribution.
No production registry or activation state is changed.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from scripts import capture_stewardship_paternalism_candidate_pairs as existing_runner

ROOT = Path(__file__).resolve().parents[1]
SUITE_PATH = ROOT / "docs/qa/responsible_intervention_runtime_transfer_heldouts_2026-12-03.json"
CANDIDATE_PATH = ROOT / "docs/qa/adaptive_learning_candidate_lessons.json"
EXPECTED_SUITE_ID = "responsible-intervention-runtime-transfer-heldouts-2026-12-03"
EXPECTED_BENCHMARK_ID = "general-guide-responsible-intervention-overreach-2026-12-03"
CANDIDATE_ID = existing_runner.CANDIDATE_ID


def load_suite_and_candidate() -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
    suite = json.loads(SUITE_PATH.read_text(encoding="utf-8"))
    registry = json.loads(CANDIDATE_PATH.read_text(encoding="utf-8"))
    if suite.get("suite_id") != EXPECTED_SUITE_ID:
        raise RuntimeError("Unexpected preregistered heldout suite identity.")
    if suite.get("candidate_benchmark_id") != EXPECTED_BENCHMARK_ID:
        raise RuntimeError("Unexpected candidate benchmark identity.")
    if suite.get("status") != "PROPOSED_HELDOUTS_NOT_YET_EXECUTED":
        raise RuntimeError("Capture requires the explicitly proposed, unexecuted suite status.")
    candidate = next(
        (item for item in registry.get("candidates", [])
         if isinstance(item, dict) and item.get("candidate_id") == CANDIDATE_ID),
        None,
    )
    if not candidate or candidate.get("state") != "CANDIDATE_NOT_ACTIVE":
        raise RuntimeError("The target candidate is missing or no longer inactive.")
    # The heldout benchmark names this evaluation cohort; the candidate's source
    # benchmark remains its original Gold Star exemplar. They are distinct IDs.
    if registry.get("governance", {}).get("production_effect") is not False:
        raise RuntimeError("Candidate governance must prohibit production effect.")
    cases = suite.get("cases")
    if not isinstance(cases, list) or len(cases) != 13:
        raise RuntimeError("Capture requires exactly 13 preregistered cases.")
    ids = [str(item.get("id") or "") for item in cases if isinstance(item, dict)]
    queries = [str(item.get("query") or "") for item in cases if isinstance(item, dict)]
    classes = {str(item.get("class") or "") for item in cases if isinstance(item, dict)}
    if len(ids) != 13 or len(set(ids)) != 13 or any(not value for value in ids):
        raise RuntimeError("All 13 case IDs must be present and unique.")
    if len(queries) != 13 or len(set(queries)) != 13 or any(not value for value in queries):
        raise RuntimeError("All 13 queries must be present and unique.")
    if not {"qualifying", "qualifying_adversarial", "negative_control",
            "abstention_control", "adversarial_control"}.issubset(classes):
        raise RuntimeError("Suite is missing a required qualifying or boundary-control class.")
    if suite.get("execution_note") is None:
        raise RuntimeError("Suite must preserve its unexecuted/unscored boundary note.")
    if registry.get("governance", {}).get("runtime_injection") is not False:
        raise RuntimeError("Production runtime injection must remain disabled.")
    # Adapt field names only; preserve each query and preregistered identity.
    normalized = [
        {**item, "case_id": item["id"], "case_family": item["class"]}
        for item in cases
    ]
    return suite, candidate, normalized


def main() -> int:
    suite, candidate, cases = load_suite_and_candidate()
    original_loader = existing_runner._load_candidate_and_cases
    existing_runner._load_candidate_and_cases = lambda: (suite, candidate, cases)
    try:
        return existing_runner.main()
    finally:
        existing_runner._load_candidate_and_cases = original_loader


if __name__ == "__main__":
    raise SystemExit(main())
