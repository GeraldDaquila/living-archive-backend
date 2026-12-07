import json
from pathlib import Path


def test_institutional_purpose_drift_gold_star_is_approved_and_bounded():
    registry = json.loads(Path("docs/qa/gold_star_registry.json").read_text())
    matches = [item for item in registry["records"] if item.get("benchmark_id") == "general-guide-institutional-purpose-drift-structural-recovery-2026-12-07"]
    assert len(matches) == 1
    item = matches[0]
    assert item["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert item["query"] == "Why do institutions drift from their stated purpose?"
    assert item["rating_out_of_10"] == 9.5
    assert item["explicit_user_elevation_approval"] is True
    assert item["freeze_policy"] == "immutable_user_approved_gold_standard"
    assert item["numbering_status"] == "UNASSIGNED"
    assert item["runtime_transfer"] is False
    caps = item["gold_star_capabilities"]
    assert caps["exact_answer_authority"] is False
    assert caps["active_quality_contributor"] is False
    assert caps["deterministic_fallback_eligible"] is False
    assert "purpose been made answerable to the machinery" in item["expected_response"]
    assert "institutional continuity with fidelity to purpose" in item["expected_response"]
    assert "issue #2693" in item["elevation_approval_evidence"].lower()
