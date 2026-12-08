import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs/qa/gold_standard_registry.json"
FIXTURE = ROOT / "tests/fixtures/general-guide-philippines-parenting-risk-hope-family-choice-gold-star-2026-12-08.json"
BENCHMARK_ID = "general-guide-philippines-parenting-risk-hope-family-choice-gold-star-2026-12-08"


def test_philippines_parenting_response_is_approved_as_standalone_quality_exemplar():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    record = next(item for item in registry["records"] if item["benchmark_id"] == BENCHMARK_ID)
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["query"] == fixture["query"]
    assert record["expected_response"] == fixture["expected_response"]
    assert record["user_reviewed_response"] is True
    assert record["explicit_user_elevation_approval"] is True
    assert record["question_family_review"] == fixture["question_family_review"]
    capabilities = record["gold_star_capabilities"]
    assert capabilities["generation_class"] == "user_approved_response_quality_exemplar"
    assert capabilities["standalone_response_quality_exemplar"] is True
    assert capabilities["exact_answer_authority"] is True
    assert capabilities["exact_question_only_serving"] is True
    assert capabilities["active_quality_contributor"] is False
    assert capabilities["deterministic_fallback_eligible"] is False
    assert record["runtime_transfer"] is False
    assert capabilities["active_quality_contributor"] is False
    assert capabilities["deterministic_fallback_eligible"] is False
    assert record["gold_star_number"] is None
    assert record["numbering_status"] == "UNASSIGNED"
    assert record["provenance"]["live_render_evidence_status"] == "NOT_COLLECTED_NOT_CLAIMED"
    assert record["observed_doorway_title"] == fixture["observed_doorway_title"]
    assert record["provenance"]["canonical_destination_verification"]["permalink"].startswith("https://geralddaquila.com/")


def test_approved_standalone_gold_star_is_available_for_exact_query_only():
    import gold_star_lessons as lessons

    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    selected = lessons.select_lesson_candidates(fixture["query"])
    assert len(selected) == 1
    assert selected[0]["benchmark_id"] == BENCHMARK_ID
    assert selected[0]["exact"] is True
    assert selected[0]["exact_answer_authority"] is True
    assert selected[0]["runtime_transfer"] is False
    assert selected[0]["deterministic_fallback_eligible"] is False


def test_approved_standalone_gold_star_cannot_transfer_to_paraphrase():
    import gold_star_lessons as lessons

    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    paraphrase = "What makes Filipino families want children despite poverty and disaster exposure?"
    selected = lessons.select_lesson_candidates(paraphrase)
    assert all(item["benchmark_id"] != BENCHMARK_ID for item in selected)
