"""Regression contract for ALE retirement and exact Gold Star baseline serving."""

import ast
from pathlib import Path

from general_guide_gold_standards import resolve_exact_gold_standard
from gold_star_lessons import select_lesson_candidates


QUESTION = "How should a person act when they cannot model the whole system?"
BENCHMARK_ID = "general-guide-act-responsibly-without-whole-system-model-2026-12-06"


def test_approved_whole_system_gold_star_is_served_as_exact_query_baseline():
    standard = resolve_exact_gold_standard(QUESTION)
    assert standard is not None
    assert standard["benchmark_id"] == BENCHMARK_ID
    assert standard["expected_response"].startswith(
        "When a person cannot model the whole system, the most reliable approach"
    )
    assert "In short: act on what you can affect" in standard["expected_response"]
    assert standard["forbids_doorway"] is False
    assert standard["expected_doorway"]["title"] == "ARC XII — Complexity & Systems Thinking"


def test_non_runtime_exact_gold_star_is_not_transferred_to_paraphrases():
    candidates = select_lesson_candidates(
        "How can I act responsibly when I do not understand the whole system?"
    )
    assert BENCHMARK_ID not in {item["benchmark_id"] for item in candidates}


def test_exact_answer_authority_is_loadable_but_not_cross_question_transfer():
    # Exact-authority records now count as loaded lessons for registry/count
    # integrity. That inventory fact must not turn their response into a
    # structural lesson or authorize paraphrase/fallback transfer.
    candidates = select_lesson_candidates(QUESTION)
    matching = [item for item in candidates if item["benchmark_id"] == BENCHMARK_ID]
    assert len(matching) == 1
    assert matching[0]["exact"] is True
    assert matching[0]["exact_answer_authority"] is True
    assert matching[0]["runtime_transfer"] is False
    assert matching[0]["deterministic_fallback_eligible"] is False

    resolved = resolve_exact_gold_standard(QUESTION)
    assert resolved is not None
    assert resolved["benchmark_id"] == BENCHMARK_ID


def test_deterministic_composition_prioritizes_exact_gold_star_before_broad_recovery():
    source = Path("main.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    function = next(
        node for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == "_basic_inquiry_round1_deterministic_response"
    )
    exact_lookup = next(
        node for node in ast.walk(function)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "resolve_exact_gold_standard"
    )
    broad_recovery = next(
        node for node in ast.walk(function)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "_broad_existential_recovery"
    )
    assert exact_lookup.lineno < broad_recovery.lineno
    exact_return = next(
        node for node in ast.walk(function)
        if isinstance(node, ast.Return)
        and isinstance(node.value, ast.Dict)
        and any(
            isinstance(key, ast.Constant) and key.value == "provider"
            and isinstance(value, ast.Constant)
            and value.value == "gold_standard_registry_deterministic_fallback"
            for key, value in zip(node.value.keys, node.value.values)
        )
    )
    assert exact_return.lineno < broad_recovery.lineno
