import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs" / "qa" / "gold_standard_registry.json"
FIXTURE = ROOT / "tests" / "fixtures" / "general-guide-organizational-systems-reward-truth-telling-2026-12-07.json"
BENCHMARK_ID = "general-guide-organizational-systems-reward-truth-telling-2026-12-07"


def test_truth_telling_gold_star_is_frozen_and_bounded():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    matches = [item for item in registry["records"] if item["benchmark_id"] == BENCHMARK_ID]
    assert len(matches) == 1
    record = matches[0]
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["query"] == fixture["query"]
    assert record["expected_response"] == fixture["expected_response"]
    assert record["user_reviewed_response"] is True
    assert record["explicit_user_elevation_approval"] is True
    assert record["user_approved_at"] == "2026-12-07"
    assert record["assistant_assessment_out_of_10"] == 9.0
    assert record["rating_out_of_10"] is None
    assert record["freeze_policy"] == "immutable_user_approved_gold_standard"
    assert record["runtime_transfer"] is False
    caps = record["gold_star_capabilities"]
    assert caps["standalone_response_quality_exemplar"] is True
    assert caps["exact_answer_authority"] is False
    assert caps["active_quality_contributor"] is False
    assert caps["deterministic_fallback_eligible"] is False
    assert record["expected_doorway"] is None
    assert record["doorway_status"] == "OBSERVED_UNVERIFIED_NOT_APPROVED"
    assert record["observed_doorway_title"] == "The Sovereign Leader: How to Practice Stewardship When Systems Fail."
    assert record["provenance"]["live_render_verification"]["screenshot_sha256"] == "0f34180f168df3295749c65b80d18902b9194fe92e6e2ec4935351bbc8681ba4"
    assert record["numbering_status"] == "UNASSIGNED"
    assert fixture["expected_response"].startswith("Organizational systems can reward truth-telling")
    assert "Create safe reporting channels" in fixture["expected_response"]
    assert "Reward early disclosure" in fixture["expected_response"]
    approved = [item for item in registry["records"] if item["status"] == "USER_APPROVED_GOLD_STANDARD"]
    assert registry["integrity_audit"]["approved_gold_star_count"] == len(approved)
    assert registry["integrity_audit"]["registry_record_count"] == len(registry["records"])
