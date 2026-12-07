import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs/qa/gold_standard_registry.json"
NEAR_MISS = ROOT / "tests/fixtures/archive-inquiry-certainty-nearmiss-2026-11-30.json"
FIXTURE = ROOT / "tests/fixtures/general-guide-archive-inquiry-certainty-gold-star-2026-11-30.json"
QUESTION = "How does the Archive distinguish inquiry from certainty?"
BENCHMARK_ID = "general-guide-archive-inquiry-certainty-2026-11-30"


def test_near_miss_is_preserved_verbatim_and_not_reclassified():
    near = json.loads(NEAR_MISS.read_text(encoding="utf-8"))
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert near["status"] == "immutable_near_miss"
    assert near["gold_star"] is False
    assert near["question"] == QUESTION
    assert fixture["expected_response"] == near["response"]


def test_gold_star_registry_record_preserves_answer_and_adds_verified_doorway():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    record = next(r for r in registry["records"] if r["benchmark_id"] == BENCHMARK_ID)
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["query"] == fixture["question"] == QUESTION
    assert record["expected_response"] == fixture["expected_response"]
    assert record["expected_response"] == json.loads(NEAR_MISS.read_text(encoding="utf-8"))["response"]
    assert record["expected_doorway"] == {key: fixture["doorway"][key] for key in ("title", "url", "rationale")}
    assert record["doorway_status"] == "VERIFIED_CANONICAL_DESTINATION"
    assert record["user_reviewed_response"] is True
    assert record["explicit_user_elevation_approval"] is True
    assert record["runtime_transfer"] is False
    assert record["rating"] is None
    assert record["rating_out_of_10"] is None
    assert record["assistant_assessment_out_of_10"] == 9.7
    capabilities = record["gold_star_capabilities"]
    assert capabilities["standalone_response_quality_exemplar"] is True
    assert capabilities["exact_answer_authority"] is False
    assert capabilities["deterministic_fallback_eligible"] is False
    assert capabilities["active_quality_contributor"] is False
    assert record["question_family_review"]["family_id"] == "qf-5f5cda30b67890ea"
    assert fixture["gold_star"]["approved"] is True
    assert fixture["gold_star"]["runtime_transfer"] is False


def test_query_selects_the_canonical_levels_of_claim_doorway_at_the_shared_boundary(monkeypatch):
    import fastembed

    class _EmbeddingStub:
        model = None
        def embed(self, *_args, **_kwargs):
            return iter(())

    monkeypatch.setattr(fastembed, "TextEmbedding", lambda **_kwargs: _EmbeddingStub())
    import main

    expected = {
        "title": "Levels of Claim",
        "url": "https://geralddaquila.com/levels-of-claim/",
    }
    assert main._select_verified_doorway_conceptual_family(QUESTION) == "extraordinary_claim_discernment"
    selected = main._select_guide_node_fallback_doorway(QUESTION)
    assert selected["title"] == expected["title"]
    assert selected["url"] == expected["url"]
    assert "inquiry" in selected["rationale"].casefold()
    finalized = main._guide_restore_verified_doorway(
        {"response": "The answer remains unchanged.", "answer_basis": {"kind": "general_knowledge"}},
        QUESTION,
    )
    assert finalized["response"] == "The answer remains unchanged."
    assert finalized["doorway_title"] == expected["title"]
    assert finalized["doorway_url"] == expected["url"]
    assert finalized["doorway_selection_status"] == "VERIFIED_RELEVANT_DESTINATION"


def test_selector_does_not_capture_generic_non_archive_questions(monkeypatch):
    import fastembed

    class _EmbeddingStub:
        model = None
        def embed(self, *_args, **_kwargs):
            return iter(())

    monkeypatch.setattr(fastembed, "TextEmbedding", lambda **_kwargs: _EmbeddingStub())
    import main
    assert main._select_verified_doorway_conceptual_family(
        "How does a scientist distinguish inquiry from certainty?"
    ) is None


def test_canonical_registry_audit_counts_reconcile_after_addition():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    records = registry["records"]
    approved = [r for r in records if r.get("status") == "USER_APPROVED_GOLD_STANDARD"]
    active = [r for r in approved if r.get("runtime_transfer") is True]
    quality = [r for r in approved if r.get("gold_star_capabilities", {}).get("generation_class") == "user_approved_response_quality_exemplar"]
    standalone = [r for r in quality if r.get("gold_star_capabilities", {}).get("standalone_response_quality_exemplar") is True]
    unassigned = [r for r in approved if r.get("numbering_status") == "UNASSIGNED"]
    numbered = [r for r in approved if r.get("numbering_status") == "ASSIGNED"]
    exact_only = [
        r for r in approved
        if r.get("runtime_transfer") is False
        and not r.get("superseded_by_benchmark_id")
        and (\n            r.get("gold_star_capabilities", {}).get("generation_class") != "user_approved_response_quality_exemplar"\n            or r.get("runtime_exact_answer_authority_delegated") is True\n        )
    ]
    superseded = [r for r in approved if r.get("superseded_by_benchmark_id")]
    pending = [r for r in records if r.get("status") == "RECOVERED_HISTORICAL_RESPONSE_PENDING_APPROVAL_EVIDENCE"]
    audit = registry["integrity_audit"]
    assert registry["audit"] == audit
    assert len(records) == audit["registry_record_count"]
    assert len(approved) == audit["approved_gold_star_count"]
    assert len(active) == audit["active_quality_contributor_count"]
    assert len(quality) == audit["approved_response_quality_exemplar_count"]
    assert len(standalone) == audit["standalone_response_quality_exemplar_count"]
    assert len(unassigned) == audit["unassigned_approved_gold_star_count"]
    assert len(numbered) == audit["numbered_gold_star_record_count"]
    assert max(r["gold_star_number"] for r in numbered) == audit["highest_assigned_gold_star_number"]
    assert len(exact_only) == audit["exact_query_only_successor_count"]
    assert len(superseded) == audit["superseded_historical_reference_count"]
    assert len(pending) == audit["pending_approval_evidence_count"]
    assert len(registry["numbering_gap_register"]) == audit["documented_numbering_gap_count"]
    assert any(r.get("benchmark_id") == "general-guide-inner-mission-pattern-discernment-2026-12-02" for r in approved)
