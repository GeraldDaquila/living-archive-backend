"""Canonical governance test for the corpus-conflict handling Gold Star."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs/qa/gold_standard_registry.json"
FIXTURE = ROOT / "tests/fixtures/general-guide-corpus-conflict-handling-gold-star-2026-11-30.json"
NEAR_MISS = ROOT / "tests/fixtures/corpus-conflict-handling-nearmiss-2026-11-30.json"
BENCHMARK_ID = "general-guide-corpus-conflict-handling-2026-11-30"


def test_corpus_conflict_gold_star_matches_frozen_fixture_and_nearmiss_is_preserved():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    near_miss = json.loads(NEAR_MISS.read_text(encoding="utf-8"))
    record = next(item for item in registry["records"] if item["benchmark_id"] == BENCHMARK_ID)

    assert record == fixture
    assert near_miss["disposition"] == "IMMUTABLE_NEAR_MISS"
    assert near_miss["response"] != record["expected_response"]
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["user_reviewed_response"] is True
    assert record["explicit_user_elevation_approval"] is True
    assert record["assistant_assessment_out_of_10"] == 9.6
    assert record["runtime_transfer"] is False
    assert record["numbering_status"] == "UNASSIGNED"
    assert record["doorway_status"] == "NOT_EVALUATED"
    assert record["expected_doorway"] is None
    capabilities = record["gold_star_capabilities"]
    assert capabilities["generation_class"] == "user_approved_response_quality_exemplar"
    assert capabilities["standalone_response_quality_exemplar"] is True
    assert capabilities["exact_answer_authority"] is False
    assert capabilities["active_quality_contributor"] is False
    assert capabilities["deterministic_fallback_eligible"] is False
    assert record["question_family_review"]["family_id"] == "qf-83ae73846c0abb31"
    assert record["question_family_review"]["classification"] == "NEW_QUESTION_FAMILY"
    assert record["provenance"]["original_near_miss"].endswith("corpus-conflict-handling-nearmiss-2026-11-30.json")
    assert "not reducible to empirical adjudication" in record["expected_response"]
    assert "what evidence or source comparison could change the assessment" in record["expected_response"]
    assert registry["integrity_audit"]["registry_record_count"] == len(registry["records"])
    assert registry["integrity_audit"]["approved_gold_star_count"] == sum(1 for item in registry["records"] if item.get("status") == "USER_APPROVED_GOLD_STANDARD")
    assert registry["integrity_audit"]["approved_response_quality_exemplar_count"] == sum(1 for item in registry["records"] if item.get("status") == "USER_APPROVED_GOLD_STANDARD" and item.get("gold_star_capabilities", {}).get("generation_class") == "user_approved_response_quality_exemplar")
    assert registry["integrity_audit"]["standalone_response_quality_exemplar_count"] == sum(1 for item in registry["records"] if item.get("status") == "USER_APPROVED_GOLD_STANDARD" and item.get("gold_star_capabilities", {}).get("standalone_response_quality_exemplar") is True)
    assert registry["integrity_audit"]["unassigned_approved_gold_star_count"] == sum(1 for item in registry["records"] if item.get("status") == "USER_APPROVED_GOLD_STANDARD" and item.get("numbering_status") == "UNASSIGNED")
