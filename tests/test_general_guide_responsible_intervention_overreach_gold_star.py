import json
from pathlib import Path


def test_responsible_intervention_overreach_is_frozen_standalone_gold_star():
    root = Path(__file__).resolve().parents[1]
    registry = json.loads(
        (root / "docs/qa/gold_standard_registry.json").read_text(encoding="utf-8")
    )
    fixture = json.loads(
        (
            root
            / "tests/fixtures/general-guide-responsible-intervention-overreach-2026-12-03.json"
        ).read_text(encoding="utf-8")
    )
    record = next(
        item
        for item in registry["records"]
        if item["benchmark_id"] == fixture["benchmark_id"]
    )
    capabilities = record["gold_star_capabilities"]

    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["query"] == "What distinguishes responsible intervention from overreach?"
    assert record["query"] == fixture["query"]
    assert record["expected_response"] == fixture["expected_response"]
    assert record["expected_doorway"] == fixture["expected_doorway"]
    assert record["doorway_status"] == "VERIFIED_CANONICAL_DESTINATION"
    assert record["expected_doorway"]["title"] == "Global Editorial Integrity Principle"
    assert record["expected_doorway"]["url"] == (
        "https://geralddaquila.com/global-editorial-integrity-principle/"
    )
    assert record["provenance"]["screenshot_sha256"] == (
        "eba51664945ee24f8279ae25d2048e09df7f47d5ddb11d54400a8deaed9e2d78"
    )
    assert record["provenance"]["live_render_verification"]["doorway_verified_page_id"] == 76838
    assert record["user_reviewed_response"] is True
    assert record["explicit_user_elevation_approval"] is True
    assert record["runtime_transfer"] is False
    assert capabilities["generation_class"] == "user_approved_response_quality_exemplar"
    assert capabilities["standalone_response_quality_exemplar"] is True
    assert capabilities["exact_answer_authority"] is False
    assert capabilities["active_quality_contributor"] is False
    assert capabilities["deterministic_fallback_eligible"] is False
    assert record["question_family_review"]["family_id"] == "qf-31d9cf4551c31b93"
    assert record["question_family_review"]["classification"] == "NEW_QUESTION_FAMILY"
    assert record["question_family_review"]["related_benchmark_ids"] == []
    assert record["numbering_status"] == "UNASSIGNED"
