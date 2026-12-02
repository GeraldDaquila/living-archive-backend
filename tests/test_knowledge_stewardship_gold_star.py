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
    assert candidate["gold_star_capabilities"]["exact_answer_authority"] is False
    assert candidate["gold_star_capabilities"]["standalone_response_quality_exemplar"] is True
    assert candidate["runtime_exact_query_successor"] == "general-guide-knowledge-stewardship-exact-query-release-2026-12-02"
    assert candidate["runtime_exact_answer_authority_delegated"] is True
    assert candidate["gold_star_capabilities"]["active_quality_contributor"] is False
    assert candidate["gold_star_capabilities"]["deterministic_fallback_eligible"] is False
    assert candidate["numbering_status"] == "UNASSIGNED"
    assert candidate["provenance"]["near_miss_reference"].endswith("nearmiss-visitor-2026-12-02.json")
    assert candidate["expected_doorway"]["url"] == "https://geralddaquila.com/knowledge-stewardship-in-the-ai-era/"
    assert candidate["expected_doorway"]["rationale"] == "This related Living Archive resource offers a further point of exploration for the subject raised in your question. It is a separate reading pathway, not a claim that the page is the source of every statement in the answer."
    answer = candidate["expected_response"]
    assert "## Three connected responsibilities" in answer
    assert "## What stewardship asks in practice" in answer
    assert "## A concrete example" in answer
    assert "The Living Archive does not provide a formal doctrine" not in answer
    assert "community archive preserving oral histories" in answer
    assert "privacy, safety, confidentiality, and intellectual-property rights" in answer
    assert hashlib.sha256(answer.encode("utf-8")).hexdigest() == "53fa7eab84b95df37625b51fe92f34333319ec065c7e3425c21287f1768880e8"
    audit = registry["integrity_audit"]
    approved = [x for x in registry["records"] if x.get("status") == "USER_APPROVED_GOLD_STANDARD"]
    assert audit == registry["audit"]
    assert audit["registry_record_count"] == len(registry["records"])
    assert audit["approved_gold_star_count"] == len(approved)
    assert audit["approved_response_quality_exemplar_count"] == sum(1 for x in approved if x.get("gold_star_capabilities", {}).get("generation_class") == "user_approved_response_quality_exemplar")
    assert audit["standalone_response_quality_exemplar_count"] == sum(1 for x in approved if x.get("gold_star_capabilities", {}).get("standalone_response_quality_exemplar") is True)


def test_exact_knowledge_stewardship_query_resolves_to_complete_approved_answer():
    from general_guide_gold_standards import resolve_exact_gold_standard

    standard = resolve_exact_gold_standard("How does stewardship apply to knowledge itself?")
    assert standard is not None
    assert standard["benchmark_id"] == "general-guide-knowledge-stewardship-exact-query-release-2026-12-02"
    assert standard["expected_response"].startswith(
        "Stewardship applied to knowledge means treating knowledge as something held in trust"
    )
    assert "## Three connected responsibilities" in standard["expected_response"]
    assert "## What stewardship asks in practice" in standard["expected_response"]
    assert "## A concrete example" in standard["expected_response"]
    assert "community archive preserving oral histories" in standard["expected_response"]
    assert standard["doorway_title"] == "Knowledge Stewardship in the AI Era"
    assert standard["doorway_url"] == "https://geralddaquila.com/knowledge-stewardship-in-the-ai-era/"
    assert standard["doorway_rationale"] == "This related Living Archive resource offers a further point of exploration for the subject raised in your question. It is a separate reading pathway, not a claim that the page is the source of every statement in the answer."
    assert standard["expected_doorway"]["rationale"] == standard["doorway_rationale"]


def test_knowledge_stewardship_authority_does_not_fuzzily_capture_related_questions():
    from general_guide_gold_standards import resolve_exact_gold_standard

    assert resolve_exact_gold_standard("How should we steward shared knowledge?") is None


def test_exact_query_release_candidate_preserves_gold_star_authority_boundaries():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    predecessor = next(
        item for item in registry["records"]
        if item["benchmark_id"] == "general-guide-knowledge-stewardship-2026-12-02"
    )
    candidate = next(
        item for item in registry["exact_query_release_candidates"]
        if item["benchmark_id"] == "general-guide-knowledge-stewardship-exact-query-release-2026-12-02"
    )
    assert predecessor["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert predecessor["runtime_transfer"] is False
    assert predecessor["gold_star_capabilities"]["exact_answer_authority"] is False
    assert predecessor["runtime_exact_query_successor"] == candidate["benchmark_id"]
    assert candidate["status"] == "USER_APPROVED_RELEASE_CANDIDATE"
    assert candidate["replaces_exact_query_runtime_authority_of"] == predecessor["benchmark_id"]
    assert candidate["query"] == predecessor["query"]
    assert candidate["expected_response"] == predecessor["expected_response"]
    assert candidate["expected_doorway"] == predecessor["expected_doorway"]
    assert candidate["runtime_transfer"] is False
    assert candidate["gold_star_capabilities"]["exact_answer_authority"] is True
    assert candidate["gold_star_capabilities"]["active_quality_contributor"] is False
    assert candidate["gold_star_capabilities"]["deterministic_fallback_eligible"] is False
    assert registry["audit"]["registry_record_count"] == len(registry["records"])
    assert registry["integrity_audit"] == registry["audit"]
