import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NEAR_MISS = ROOT / "tests/fixtures/archive-is-living-nearmiss-2026-12-02.json"
FIXTURE = ROOT / "tests/fixtures/general-guide-archive-is-living-gold-star-2026-12-02.json"
REGISTRY = ROOT / "docs/qa/gold_standard_registry.json"
QUESTION = 'What does it mean to say the Archive is "living"?'
BENCHMARK_ID = "general-guide-archive-is-living-meaning-2026-12-02"


def _import_main_without_downloading_embedding_model(monkeypatch):
    import fastembed

    class _EmbeddingStub:
        model = None

        def embed(self, *_args, **_kwargs):
            return iter(())

    monkeypatch.setattr(fastembed, "TextEmbedding", lambda **_kwargs: _EmbeddingStub())
    import main
    return main


def test_original_response_is_preserved_as_immutable_near_miss():
    near = json.loads(NEAR_MISS.read_text(encoding="utf-8"))
    assert near["status"] == "immutable_near_miss"
    assert near["gold_star"] is False
    assert near["question"] == QUESTION
    assert "I can't define it mean to say" in near["response"]
    assert near["doorway"]["observed_title"] == "Why Do I Feel Guilty When I Say No?"
    assert near["assessment"]["disposition"] == "near_miss"


def test_successor_defines_the_institutional_sense_and_distinguishes_symbolic_usage():
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    answer = fixture["expected_response"].casefold()
    assert fixture["status"] == "immutable_user_approved_gold_star"
    assert fixture["question"] == QUESTION
    assert "continuously evolving body" in answer
    assert "interconnected knowledge" in answer
    assert "context and relationships" in answer
    assert "symbolic/ontological" in answer
    assert "beyond revision" in answer
    assert fixture["near_miss_reference"] == "tests/fixtures/archive-is-living-nearmiss-2026-12-02.json"
    assert fixture["doorway"]["title"] == "Living Archives"
    assert fixture["doorway"]["url"] == "https://geralddaquila.com/living-archives/"
    assert fixture["doorway"]["verification"]["post_id"] == 62661


def test_question_selects_only_the_verified_living_archives_doorway(monkeypatch):
    main = _import_main_without_downloading_embedding_model(monkeypatch)
    assert main._select_verified_doorway_conceptual_family(QUESTION) == "living_archive_meaning"
    selected = main._select_guide_node_fallback_doorway(QUESTION)
    assert selected["title"] == "Living Archives"
    assert selected["url"] == "https://geralddaquila.com/living-archives/"
    assert "memory" in selected["rationale"].casefold()
    assert "continuity" in selected["rationale"].casefold()


def test_selector_does_not_capture_unrelated_or_personal_living_questions(monkeypatch):
    main = _import_main_without_downloading_embedding_model(monkeypatch)
    assert main._select_verified_doorway_conceptual_family(
        "How do archives preserve old paper records?"
    ) is None
    assert main._select_verified_doorway_conceptual_family(
        "How do I become a living person?"
    ) is None
    assert main._select_verified_doorway_conceptual_family(
        "What does it mean to be a living archive?"
    ) is None


def test_terminal_doorway_restoration_preserves_the_answer(monkeypatch):
    main = _import_main_without_downloading_embedding_model(monkeypatch)
    payload = {"response":"The answer text remains unchanged.","answer_basis":{"kind":"general_knowledge"}}
    result = main._guide_restore_verified_doorway(payload, QUESTION)
    assert result["response"] == payload["response"]
    assert result["doorway_title"] == "Living Archives"
    assert result["doorway_url"] == "https://geralddaquila.com/living-archives/"
    assert result["doorway_selection_status"] == "VERIFIED_RELEVANT_DESTINATION"


def test_registry_record_is_standalone_and_does_not_claim_runtime_authority():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    record = next(r for r in registry["records"] if r["benchmark_id"] == BENCHMARK_ID)
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["query"] == QUESTION
    assert record["expected_response"] == fixture["expected_response"]
    assert record["expected_doorway"] is None
    assert record["doorway_status"] == "OBSERVED_UNVERIFIED_NOT_APPROVED"
    assert record["observed_doorway_title"] == "Why Do I Feel Guilty When I Say No?"
    assert record["candidate_doorway"]["title"] == fixture["doorway"]["title"]
    assert record["candidate_doorway"]["url"] == fixture["doorway"]["url"]
    assert record["candidate_doorway"]["live_render_status"] == "NOT_YET_VERIFIED"
    evidence = record["provenance"]["live_render_verification"]
    assert evidence["status"] == "USER_SUPPLIED_PRE_ADMISSION_LIVE_VISITOR_SCREENSHOT_REVIEWED"
    assert evidence["visitor_question"] == QUESTION
    assert evidence["screenshot_sha256"] == fixture["provenance"]["live_render_verification"]["screenshot_sha256"]
    assert evidence["doorway_decision"] == "OBSERVED_UNVERIFIED_NOT_APPROVED"
    assert evidence["doorway_title"] == record["observed_doorway_title"]
    assert evidence["doorway_url"] == ""
    assert record["runtime_transfer"] is False
    assert record["gold_star_capabilities"]["standalone_response_quality_exemplar"] is True
    assert record["gold_star_capabilities"]["exact_answer_authority"] is False
    assert record["gold_star_capabilities"]["active_quality_contributor"] is False
    assert record["gold_star_capabilities"]["deterministic_fallback_eligible"] is False
    assert record["numbering_status"] == "UNASSIGNED"
    assert record["question_family_review"]["family_id"] == "qf-08ee1834c07d4233"
