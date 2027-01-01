"""Final-delivery completeness contract for lived friendship-boundary questions."""

import importlib.util
from pathlib import Path

from lived_friendship_boundary_recovery import (
    build_lived_friendship_boundary_recovery,
    is_lived_friendship_boundary_question,
    is_lived_friendship_boundary_response_complete,
)

TARGET = (
    "I am struggling with a friendship where I want to be understood "
    "but also need boundaries."
)


def test_native_lived_friendship_recovery_meets_its_completeness_floor():
    answer = build_lived_friendship_boundary_recovery(TARGET)
    assert answer
    assert is_lived_friendship_boundary_response_complete(answer)


def test_generic_friendship_advice_does_not_pass_the_completeness_floor():
    assert not is_lived_friendship_boundary_response_complete(
        "You should communicate clearly with your friend and try to understand each other."
    )


def test_non_lived_archive_lookup_is_not_classified_as_friendship_guidance():
    query = "Can you find an article in the Living Archive about friendship and boundaries?"
    assert not is_lived_friendship_boundary_question(query)


def test_actual_outer_visitor_boundary_reasserts_complete_friendship_answer(monkeypatch):
    helper_path = Path(__file__).resolve().parent / "test_gold_star_visitor_boundary.py"
    helper_spec = importlib.util.spec_from_file_location(
        "gold_star_visitor_boundary_test_helpers", helper_path
    )
    helper_module = importlib.util.module_from_spec(helper_spec)
    assert helper_spec is not None and helper_spec.loader is not None
    helper_spec.loader.exec_module(helper_module)

    payload = {
        "ok": True,
        "query": TARGET,
        "intent": "TOPICAL_INQUIRY",
        "response": "You should communicate clearly with your friend.",
        "response_provenance": {
            "class": "llm",
            "provider": "test-provider",
            "model": "test-model",
            "llm_invoked": True,
        },
    }
    result, status = helper_module._run_outer_visitor_boundary(monkeypatch, payload)

    assert status == 200
    assert result["response"] == build_lived_friendship_boundary_recovery(TARGET)
    assert is_lived_friendship_boundary_response_complete(result["response"])
    assert result["gold_star_v2_quality_floor"]["status"] == "pass"
    assert result["response_provenance"]["class"] == "deterministic_recovery"
    assert result["response_provenance"]["llm_candidate_admitted"] is False
    assert result["processing"] == "lived_friendship_boundary_final_delivery_reassertion"


def test_final_delivery_reassertion_preserves_exact_and_semantic_gold_star_guards():
    source = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")
    start = source.index("# Final friendship-boundary completeness check.")
    end = source.index("# Attach a fixed-schema provider trace", start)
    block = source[start:end]
    assert "_final_exact_gold_standard_authority(query) is None" in block
    assert "semantic_similarity_is_not_authority" in block
    assert "exact_standard=False" in block
    assert "apply_response_floor_boundary(" in block
