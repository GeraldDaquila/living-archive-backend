import json
from pathlib import Path

import pytest

import gold_star_runtime_contract as contract


def test_every_runtime_transfer_registry_record_has_one_canonical_review_and_valid_metadata():
    records, reviews = contract._load_authority()
    runtime = [
        record for record in records.values()
        if record.get("status") == "USER_APPROVED_GOLD_STANDARD"
        and record.get("runtime_transfer") is True
    ]
    assert len(runtime) == 150
    assert set(record["benchmark_id"] for record in runtime) == {
        benchmark_id for benchmark_id in reviews
    }
    for record in runtime:
        review = reviews[record["benchmark_id"]]
        capabilities = record.get("gold_star_capabilities") or {}
        family = review.get("reasoning_family") or capabilities.get("reasoning_family") or record.get("reasoning_family")
        boundary = review.get("abstention_boundary") or capabilities.get("abstention_boundary") or record.get("abstention_boundary")
        discipline = review.get("transferable_discipline") or capabilities.get("transferable_discipline") or record.get("transferable_discipline") or record.get("transferable_lesson")
        assert family
        assert boundary
        assert discipline


def test_runtime_candidate_contract_accepts_canonical_candidate_and_denies_authority():
    records, reviews = contract._load_authority()
    record = next(
        item for item in records.values()
        if item.get("status") == "USER_APPROVED_GOLD_STANDARD"
        and item.get("runtime_transfer") is True
    )
    review = reviews[record["benchmark_id"]]
    capabilities = record.get("gold_star_capabilities") or {}
    family = review.get("reasoning_family") or capabilities.get("reasoning_family") or record.get("reasoning_family")
    boundary = review.get("abstention_boundary") or capabilities.get("abstention_boundary") or record.get("abstention_boundary")
    candidate = {
        "benchmark_id": record["benchmark_id"],
        "query": record["query"],
        "known_theme": record["known_theme"],
        "reasoning_family": family,
        "abstention_boundary": boundary,
        "runtime_transfer": True,
        "transferable_discipline": review.get("transferable_discipline") or capabilities.get("transferable_discipline") or record.get("transferable_discipline") or record.get("transferable_lesson") or "Reviewed assertions establish a bounded reasoning discipline.",
    }
    result = contract.validate_runtime_candidate_set([candidate])
    assert result["status"] == "validated"
    assert result["candidate_ids"] == [record["benchmark_id"]]
    assert result["authority_mode"] == "structural_guidance_only"
    assert result["answer_authority_granted"] is False
    assert result["deterministic_fallback_authority_granted"] is False


@pytest.mark.parametrize("mutation", [
    {"runtime_transfer": False},
    {"reasoning_family": "unregistered_family"},
    {"abstention_boundary": "invented boundary"},
    {"query": "different question"},
])
def test_runtime_candidate_contract_rejects_permission_or_identity_drift(mutation):
    records, reviews = contract._load_authority()
    record = next(
        item for item in records.values()
        if item.get("status") == "USER_APPROVED_GOLD_STANDARD"
        and item.get("runtime_transfer") is True
    )
    review = reviews[record["benchmark_id"]]
    capabilities = record.get("gold_star_capabilities") or {}
    family = review.get("reasoning_family") or capabilities.get("reasoning_family") or record.get("reasoning_family")
    boundary = review.get("abstention_boundary") or capabilities.get("abstention_boundary") or record.get("abstention_boundary")
    candidate = {
        "benchmark_id": record["benchmark_id"],
        "query": record["query"],
        "known_theme": record["known_theme"],
        "reasoning_family": family,
        "abstention_boundary": boundary,
        "runtime_transfer": True,
        "transferable_discipline": review.get("transferable_discipline") or capabilities.get("transferable_discipline") or record.get("transferable_discipline") or record.get("transferable_lesson") or "Reviewed assertions establish a bounded reasoning discipline.",
    }
    candidate.update(mutation)
    with pytest.raises(contract.GoldStarRuntimeContractError):
        contract.validate_runtime_candidate_set([candidate])


def test_runtime_candidate_contract_rejects_duplicate_and_unregistered_ids():
    records, reviews = contract._load_authority()
    record = next(
        item for item in records.values()
        if item.get("status") == "USER_APPROVED_GOLD_STANDARD"
        and item.get("runtime_transfer") is True
    )
    review = reviews[record["benchmark_id"]]
    capabilities = record.get("gold_star_capabilities") or {}
    candidate = {
        "benchmark_id": record["benchmark_id"],
        "query": record["query"],
        "known_theme": record["known_theme"],
        "reasoning_family": review.get("reasoning_family") or capabilities.get("reasoning_family") or record.get("reasoning_family"),
        "abstention_boundary": review.get("abstention_boundary") or capabilities.get("abstention_boundary") or record.get("abstention_boundary"),
        "runtime_transfer": True,
        "transferable_discipline": review.get("transferable_discipline") or capabilities.get("transferable_discipline") or record.get("transferable_discipline") or record.get("transferable_lesson") or "Reviewed assertions establish a bounded reasoning discipline.",
    }
    with pytest.raises(contract.GoldStarRuntimeContractError):
        contract.validate_runtime_candidate_set([candidate, candidate])
    candidate["benchmark_id"] = "unregistered-gold-star"
    with pytest.raises(contract.GoldStarRuntimeContractError):
        contract.validate_runtime_candidate_set([candidate])
