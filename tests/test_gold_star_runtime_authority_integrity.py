import copy
import json
from pathlib import Path

import pytest

from scripts.validate_gold_star_runtime_authority import validate_registry

REGISTRY = Path(__file__).resolve().parents[1] / "docs/qa/gold_standard_registry.json"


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
    record["gold_star_capabilities"]["exact_question_only_serving"] = True
    with pytest.raises(ValueError, match="superseded record must not enable exact-question-only serving"):
        validate_registry(data)


def test_rejects_missing_supersession_target():
    data = json.loads(REGISTRY.read_text(encoding="utf-8"))
    record = next(r for r in data["records"] if r.get("superseded_by"))
    record["superseded_by"] = "not-a-record"
    with pytest.raises(ValueError, match="missing superseded_by record"):
        validate_registry(data)


def test_historical_secondary_2810_approval_does_not_grant_runtime_authority():
    from general_guide_gold_standards import resolve_exact_gold_standard

    query = "How do fear, identity, belonging, and status influence judgment?"
    secondary = json.loads(REGISTRY.read_text(encoding="utf-8"))
    canonical_path = REGISTRY.with_name("gold_standard_registry.json")
    canonical = json.loads(canonical_path.read_text(encoding="utf-8"))

    historical = next(
        record for record in secondary["records"]
        if record["benchmark_id"] == "general-guide-fear-identity-belonging-status-judgment-gold-standard-2026-12-10"
    )
    assert historical["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert not any(
        record.get("benchmark_id") == historical["benchmark_id"]
        for record in canonical["records"]
    )
    # The secondary registry is an immutable audit snapshot, not runtime authority.
    assert resolve_exact_gold_standard(query) is None


def test_historical_secondary_2810_record_cannot_fuzzy_transfer_or_enter_runtime():
    from general_guide_gold_standards import resolve_exact_gold_standard

    assert resolve_exact_gold_standard(
        "How do fear, identity, belonging, and status influence judgment?"
    ) is None
    assert resolve_exact_gold_standard(
        "How do fear and social identity affect people's choices?"
    ) is None
