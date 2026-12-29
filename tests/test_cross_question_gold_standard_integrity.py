"""Regression tests for cross-question Gold Standard answer leakage."""

import json
from pathlib import Path

from general_guide_gold_standards import (
    find_cross_question_standard_response,
    resolve_exact_gold_standard,
)

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs" / "qa" / "gold_standard_registry.json"


def test_institutional_definition_is_not_reused_for_constitutional_reasoning():
    payload = json.loads(REGISTRY.read_text(encoding="utf-8"))
    record = next(
        item for item in payload["records"]
        if item["benchmark_id"] == "general-guide-living-archive-definition-gold-standard-2026-10-25"
    )
    query = "What is constitutional reasoning in the Archive’s sense?"
    resolved = resolve_exact_gold_standard(query)
    assert resolved is not None
    assert resolved["benchmark_id"] == "gs-2026-11-15-constitutional-reasoning-archives-sense"
    assert resolved["expected_response"] != record["expected_response"]
    leaked = find_cross_question_standard_response(query, record["expected_response"])
    assert leaked is not None
    assert leaked["benchmark_id"] == record["benchmark_id"]


def test_exact_gold_standard_question_remains_frozen_and_eligible():
    question = "What is the Living Archive, and what is it not?"
    expected = resolve_exact_gold_standard(question)
    assert expected is not None
    assert expected["benchmark_id"] == "general-guide-living-archive-definition-gold-standard-2026-10-25"
    assert find_cross_question_standard_response(question, expected["expected_response"]) is None


def test_final_response_boundary_recomposes_instead_of_using_query_specific_patch():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    assert "_find_cross_question_standard_response(query, response)" in source
    assert "integrity_recovery=True" in source
    assert "retry did not pass question/answer alignment" in source
    assert 'if "constitutional reasoning" in _normalized_query' not in source
    assert "The Guide response integrity boundary: rejected cross-question" in source


def test_composer_has_general_constitutional_grounding_contract():
    source = (ROOT / "general_guide_composition.py").read_text(encoding="utf-8")
    assert "constitutional reasoning" in source
    assert "governing relationships" in source
    assert "recovered constitutional architecture and later interpretation" in source
    assert "recovery before translation" in source
    assert "integrity_recovery: bool = False" in source
    assert "INTEGRITY RECOVERY" in source


def test_guide_provider_budget_allows_real_inference_before_failing_closed():
    import provider_bank
    from guide_request_budget import (
        REQUEST_BUDGET_SECONDS,
        REPAIR_RESERVE_SECONDS,
        bounded_provider_timeout,
        can_attempt_repair,
    )

    # The 12-second provider-bank cap is deliberately narrower than the
    # 24-second request deadline, preserving downstream recovery and delivery time.
    assert provider_bank.GENERAL_GUIDE_FAST_FAILURE_WINDOW_SECONDS == 12.0
    assert 1 <= provider_bank.GENERAL_GUIDE_FAST_FALLBACK_MAX_CANDIDATES <= 6
    assert provider_bank.GENERAL_GUIDE_MIN_CALL_TIMEOUT_SECONDS == 5.0
    assert provider_bank.GENERAL_GUIDE_MAX_CALL_TIMEOUT_SECONDS == 8.0
    assert 5.0 <= provider_bank._provider_call_timeout("general_guide_composition", {}) <= 8.0
    assert REQUEST_BUDGET_SECONDS == 24.0
    assert REPAIR_RESERVE_SECONDS == 6.0
    assert (
        REQUEST_BUDGET_SECONDS
        - provider_bank.GENERAL_GUIDE_FAST_FAILURE_WINDOW_SECONDS
        - REPAIR_RESERVE_SECONDS
        > 0.0
    )

    # A candidate may use the remaining time, but cannot exceed it; once
    # less than the minimum viable transport window remains, fail closed.
    assert bounded_provider_timeout(7.0, 105.0, now=100.0) == 5.0
    assert bounded_provider_timeout(7.0, 100.5, now=100.0) == 0.0
    assert can_attempt_repair(106.0, now=100.0)
    assert not can_attempt_repair(105.99, now=100.0)


def test_main_has_one_frozen_gold_star_answer_gateway():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    assert "def _final_exact_gold_standard_authority(query):" in source
    assert source.count("_resolve_exact_guide_gold_standard(") == 1
    assert "_final_gold_standard = _final_exact_gold_standard_authority(query)" in source

def test_pinecone_bypass_uses_published_mirror_not_live_index():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    assert "_PINECONE_RETRIEVAL_BYPASS" in source
    assert "data = _mirror_registry_context(query_str)" in source
    assert "archive_crosslink.expand_context(" in source
    assert "str(query_str or \"\") , [], None, use_core" not in source
