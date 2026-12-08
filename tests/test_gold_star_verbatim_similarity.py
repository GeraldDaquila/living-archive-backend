"""Default exact/thematic Gold Star answer replay contract."""

import json
from pathlib import Path

from general_guide_gold_standards import (
    resolve_exact_gold_standard,
    resolve_verbatim_gold_standard,
)

ROOT = Path(__file__).resolve().parents[1]
CANDIDATE_ID = "general-guide-discernment-under-overload-2026-12-08"
CANONICAL_QUERY = "How can a person develop discernment under conditions of overload?"


def test_exact_query_resolves_frozen_gold_star_verbatim():
    result = resolve_verbatim_gold_standard(CANONICAL_QUERY)
    assert result is not None
    assert result["match_type"] == "exact"
    assert result["benchmark_id"] == CANDIDATE_ID
    registry = json.loads((ROOT / "docs/qa/gold_star_registry.json").read_text(encoding="utf-8"))
    record = next(item for item in registry["records"] if item["benchmark_id"] == CANDIDATE_ID)
    assert result["expected_response"] == record["expected_response"]


def test_strong_thematic_paraphrase_resolves_same_answer_verbatim():
    query = "How can I sharpen judgment and stay focused when overwhelmed by information and competing demands?"
    result = resolve_verbatim_gold_standard(query)
    assert result is not None
    assert result["match_type"] == "thematic_similarity"
    assert result["benchmark_id"] == CANDIDATE_ID
    assert result["expected_response"] == resolve_verbatim_gold_standard(CANONICAL_QUERY)["expected_response"]
    assert {"discernment", "overload"}.issubset(set(result["matched_topic_anchors"]))


def test_thematic_match_does_not_reuse_how_to_answer_for_causal_question():
    query = "Why does information overload make it harder to judge what matters?"
    result = resolve_verbatim_gold_standard(query)
    assert result is None or result.get("benchmark_id") != CANDIDATE_ID


def test_weak_single_topic_overlap_does_not_force_gold_star_answer():
    assert resolve_verbatim_gold_standard("How can I improve my focus?") is None or (
        resolve_verbatim_gold_standard("How can I improve my focus?")["benchmark_id"]
        != CANDIDATE_ID
    )


def test_unrelated_question_does_not_match_discernment_overload_gold_star():
    result = resolve_verbatim_gold_standard("What is a practical way to prune tomato plants?")
    assert result is None or result.get("benchmark_id") != CANDIDATE_ID


def test_composition_replays_thematic_gold_star_before_provider(monkeypatch):
    import general_guide_composition as composition

    query = "How can I sharpen judgment and stay focused when overwhelmed by information and competing demands?"

    def provider_must_not_be_called(**kwargs):
        raise AssertionError("A strong thematic Gold Star match must replay the frozen answer verbatim.")

    monkeypatch.setattr(composition, "route_with_model_bank", provider_must_not_be_called)
    result = composition.compose(use_core=object(), query=query, context_data={})
    standard = resolve_verbatim_gold_standard(query)
    assert standard is not None and standard["match_type"] == "thematic_similarity"
    assert result["provider"] == "gold_standard_registry"
    assert result["response"] == standard["expected_response"]


def test_main_final_boundary_uses_verbatim_match_resolver():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    assert "resolve_verbatim_gold_standard as _resolve_verbatim_guide_gold_standard" in source
    assert "return _resolve_verbatim_guide_gold_standard(query)" in source
    assert "response = _final_gold_standard[\"expected_response\"]" in source
