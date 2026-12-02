import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NEAR_MISS = ROOT / "tests/fixtures/general-guide-knowledge-stewardship-nearmiss-visitor-2026-12-02.json"
CANDIDATE = ROOT / "tests/fixtures/general-guide-knowledge-stewardship-gold-star-2026-12-02.json"
REGISTRY = ROOT / "docs/qa/gold_standard_registry.json"


def test_latest_knowledge_stewardship_near_miss_is_preserved_exactly():
    item = json.loads(NEAR_MISS.read_text(encoding="utf-8"))
    assert item["status"] == "immutable_near_miss"
    assert item["gold_star"] is False
    assert item["question"] == "How does stewardship apply to knowledge itself?"
    assert item["source_screenshot"]["sha256"] == "d1d0707a51d288e7b5bc170f28f393055109e38ec5515bb81dc3fd03cd2f48bc"
    assert hashlib.sha256(item["response"].encode("utf-8")).hexdigest() == item["answer_sha256"]
    assert "The Living Archive does not provide a formal doctrine of knowledge stewardship." in item["response"]


def test_knowledge_stewardship_gold_star_successor_corrects_identified_weaknesses():
    candidate = json.loads(CANDIDATE.read_text(encoding="utf-8"))
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    matches = [record for record in registry["records"] if record["benchmark_id"] == candidate["benchmark_id"]]
    assert len(matches) == 1
    record = matches[0]
    assert record == candidate
    assert candidate["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert candidate["explicit_user_elevation_approval"] is True
    assert candidate["user_reviewed_response"] is True
    assert candidate["runtime_transfer"] is False
    assert candidate["numbering_status"] == "UNASSIGNED"
    assert candidate["provenance"]["near_miss_reference"].endswith("nearmiss-visitor-2026-12-02.json")
    assert candidate["expected_doorway"]["url"] == "https://geralddaquila.com/knowledge-stewardship-in-the-ai-era/"
    answer = candidate["expected_response"]
    assert "## Three connected responsibilities" in answer
    assert "## What stewardship asks in practice" in answer
    assert "## A concrete example" in answer
    assert "The Living Archive does not provide a formal doctrine" not in answer
    assert "community archive preserving oral histories" in answer
    assert "privacy, safety, confidentiality, and intellectual-property rights" in answer
    assert hashlib.sha256(answer.encode("utf-8")).hexdigest() == "d7b77f6a3dc9f486f83a3c264af208ec46d919fed7c1416058b4c3c75bafdc2f"
    audit = registry["integrity_audit"]
    approved = [x for x in registry["records"] if x.get("status") == "USER_APPROVED_GOLD_STANDARD"]
    assert audit == registry["audit"]
    assert audit["registry_record_count"] == len(registry["records"])
    assert audit["approved_gold_star_count"] == len(approved)
    assert audit["approved_response_quality_exemplar_count"] == sum(1 for x in approved if x.get("gold_star_capabilities", {}).get("generation_class") == "user_approved_response_quality_exemplar")
    assert audit["standalone_response_quality_exemplar_count"] == sum(1 for x in approved if x.get("gold_star_capabilities", {}).get("standalone_response_quality_exemplar") is True)
