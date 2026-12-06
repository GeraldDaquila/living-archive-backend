import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = ROOT / "docs" / "qa" / "gold_standard_registry.json"
FIXTURE_PATH = ROOT / "tests" / "fixtures" / "general_guide_present_moment_orientation_gold_standard.json"


def test_present_moment_orientation_is_admitted_with_bounded_structural_transfer():
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    record = next(item for item in registry["records"] if item["benchmark_id"] == fixture["benchmark_id"])

    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["query"] == fixture["query"]
    assert record["expected_response"] == fixture["expected_response"]
    assert record["expected_doorway"] is None
    assert record["doorway_status"] == "OBSERVED_UNVERIFIED_NOT_APPROVED"
    assert record["observed_doorway_title"] == "More Than This Body"
    assert record["user_reviewed_response"] is True
    assert record["explicit_user_elevation_approval"] is True
    assert record["freeze_policy"] == "immutable_user_approved_gold_standard"
    assert record["runtime_transfer"] is True
    assert record["runtime_transfer_authorization"]["authorized_by"] == "user"
    assert record["runtime_transfer_authorization"]["scope"].startswith("Cross-question structural guidance only")
    assert record["numbering_status"] == "UNASSIGNED"
    caps = record["gold_star_capabilities"]
    assert caps["standalone_response_quality_exemplar"] is False
    assert caps["exact_answer_authority"] is False
    assert caps["active_quality_contributor"] is True
    assert caps["deterministic_fallback_eligible"] is False

    provenance = record["provenance"]
    assert provenance["screenshot_sha256"] == fixture["screenshot_sha256"]
    assert provenance["live_render_verification"]["screenshot_sha256"] == fixture["screenshot_sha256"]
    assert provenance["live_render_verification"]["doorway_url"] == ""
    assert "not cryptographically bound" in provenance["evidence_boundary"]


def test_present_moment_orientation_is_counted_in_canonical_approved_inventory():
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    approved = [item for item in registry["records"] if item.get("status") == "USER_APPROVED_GOLD_STANDARD"]
    assert len(approved) == registry["audit"]["approved_gold_star_count"]
    assert any(item["benchmark_id"] == "general-guide-present-moment-body-environment-orientation-2026-12-02" for item in approved)
