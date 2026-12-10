import copy
import json
from pathlib import Path

import pytest

from scripts.validate_gold_star_runtime_authority import validate_registry

REGISTRY = Path(__file__).resolve().parents[1] / "docs/qa/gold_star_registry.json"


def test_canonical_runtime_registry_has_unique_exact_authority_and_clean_supersession():
    report = validate_registry(json.loads(REGISTRY.read_text(encoding="utf-8")))
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    record_count = len(registry["records"])
    assert report["records"] == record_count
    assert report["unique_ids"] == record_count


def test_rejects_two_exact_authorities_for_same_normalized_query():
    data = json.loads(REGISTRY.read_text(encoding="utf-8"))
    original = next(r for r in data["records"] if r["gold_star_capabilities"].get("exact_answer_authority") is True)
    duplicate = copy.deepcopy(original)
    duplicate["benchmark_id"] += "-collision-test"
    duplicate["query"] = original["query"].strip().rstrip(".?!").upper()
    data["records"].append(duplicate)
    with pytest.raises(ValueError, match="multiple exact-answer authorities"):
        validate_registry(data)


def test_rejects_superseded_record_with_serving_authority():
    data = json.loads(REGISTRY.read_text(encoding="utf-8"))
    record = next(r for r in data["records"] if r.get("status") == "SUPERSEDED_GOLD_STANDARD" and isinstance(r.get("gold_star_capabilities"), dict))
    record["gold_star_capabilities"]["exact_answer_authority"] = True
    with pytest.raises(ValueError, match="superseded record must set exact_answer_authority=false"):
        validate_registry(data)


def test_rejects_missing_supersession_target():
    data = json.loads(REGISTRY.read_text(encoding="utf-8"))
    record = next(r for r in data["records"] if r.get("superseded_by"))
    record["superseded_by"] = "not-a-record"
    with pytest.raises(ValueError, match="missing superseded_by record"):
        validate_registry(data)


def test_owner_approved_2810_exact_query_resolves_to_immutable_runtime_answer():
    from general_guide_gold_standards import resolve_exact_gold_standard

    query = "How do fear, identity, belonging, and status influence judgment?"
    resolved = resolve_exact_gold_standard(query)
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    approved = next(
        record for record in registry["records"]
        if record["benchmark_id"] == "general-guide-fear-identity-belonging-status-judgment-gold-standard-2026-12-10"
    )

    assert approved["runtime_exact_query_authority"] is True
    assert approved["gold_star_capabilities"]["exact_answer_authority"] is True
    assert approved["gold_star_capabilities"]["deterministic_fallback_eligible"] is False
    assert resolved is not None
    assert resolved["benchmark_id"] == approved["benchmark_id"]
    assert resolved["expected_response"] == approved["expected_response"]
    assert resolved["query"] == query
    assert resolved["doorway_url"] == ""


def test_2810_exact_runtime_authority_does_not_fuzzy_transfer_to_other_question():
    from general_guide_gold_standards import resolve_exact_gold_standard

    assert resolve_exact_gold_standard(
        "How do fear, identity, belonging, and status influence judgment?"
    ) is not None
    assert resolve_exact_gold_standard(
        "How do fear and social identity affect people's choices?"
    ) is None
