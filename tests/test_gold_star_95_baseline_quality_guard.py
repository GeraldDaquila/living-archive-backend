"""Regression guard for Gold Star #95 exact-answer and responsibility quality baseline.

The approved response remains immutable. The composition contract must retain
its deeper responsibility-boundary discipline; candidate transfer stays gated.
"""
import json
from pathlib import Path

from general_guide_gold_standards import resolve_exact_gold_standard


QUERY = "How should a person act when they cannot model the whole system?"
BENCHMARK_ID = "general-guide-act-responsibly-without-whole-system-model-2026-12-06"


def test_gold_star_95_exact_query_resolves_to_canonical_approved_response():
    registry = json.loads(
        Path("docs/qa/gold_standard_registry.json").read_text(encoding="utf-8")
    )
    record = next(item for item in registry["records"] if item.get("benchmark_id") == BENCHMARK_ID)
    resolved = resolve_exact_gold_standard(QUERY)
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert resolved is not None
    assert resolved["expected_response"] == record["expected_response"]
    assert resolved["expected_response"].startswith(
        "When a person cannot model the whole system, the most reliable approach"
    )


def test_responsibility_boundary_composition_contract_preserves_system_and_shared_accountability():
    source = Path("general_guide_composition.py").read_text(encoding="utf-8")
    required = (
        "seeing a problem can create pressure to carry more than one's fair share",
        "authority, resources, and shared obligations",
        "defined contribution while naming what needs a decision, resource, or commitment from others",
        "distinguish the part the visitor can influence from the part that requires shared ownership",
        "Do not assume this is a formal diagnostic request solely because the question mentions a broken system",
    )
    assert all(clause in source for clause in required), (
        "Responsibility-boundary reasoning contract was weakened or removed."
    )


def test_reconstructed_gold_star_95_candidate_remains_review_gated_not_runtime_authority():
    candidate = json.loads(
        Path(
            "docs/qa/candidate_structural_reasoning/"
            "system_responsibility_boundary_structural_reasoning_v1.json"
        ).read_text(encoding="utf-8")
    )
    governance = candidate["governance"]
    assert governance["runtime_injection"] is False
    assert governance["runtime_transfer"] is False
    assert governance["exact_answer_authority"] is False
    assert "matched provider conditions" in " ".join(governance["promotion_requires"])
