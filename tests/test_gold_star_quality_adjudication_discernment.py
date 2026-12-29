import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs/qa/gold_star_registry.json"
FIXTURE = ROOT / "tests/fixtures/general-guide-discernment-under-overload-2026-12-08.json"
ID = "general-guide-discernment-under-overload-2026-12-08"


def test_owner_approval_is_preserved_but_failed_quality_is_not_current_gold_star():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    record = next(item for item in registry["records"] if item["benchmark_id"] == ID)
    assert record["historical_approval_status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["explicit_user_elevation_approval"] is True
    assert record["user_reviewed_response"] is True
    assert record["status"] == fixture["status"] == "QUALITY_REVOKED_PENDING_REBUILD"
    adjudication = record["quality_adjudication"]
    assert adjudication["status"] == "FAIL_GOLD_STAR_QUALITY_REVIEW"
    assert adjudication["prior_owner_approval_preserved"] is True
    assert adjudication["rating_withdrawal"].startswith("Prior 9.4/10 assistant rating withdrawn")
    assert len(adjudication["deficiencies"]) >= 5
    assert len(adjudication["required_rebuild"]) >= 5
    assert record.get("rating_out_of_10") is None
    assert record.get("assistant_assessment_out_of_10") is None


def test_failed_quality_record_has_no_gold_star_runtime_authority():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    record = next(item for item in registry["records"] if item["benchmark_id"] == ID)
    capabilities = record["gold_star_capabilities"]
    assert record["runtime_transfer"] is False
    assert capabilities["standalone_response_quality_exemplar"] is True
    assert capabilities["exact_answer_authority"] is False
    assert capabilities["active_quality_contributor"] is False
    assert capabilities["deterministic_fallback_eligible"] is False
    assert record["status"] != "USER_APPROVED_GOLD_STANDARD"


def test_quality_adjudication_policy_separates_approval_quality_engineering_and_authority():
    policy = (ROOT / "docs/qa/GOLD_STAR_QUALITY_ADJUDICATION_POLICY.md").read_text(encoding="utf-8")
    for phrase in (
        "Owner disposition", "Quality adjudication", "Engineering admission",
        "Runtime authority", "approval is not proof", "FAIL_GOLD_STAR_QUALITY_REVIEW",
        "preserve its historical approval",
    ):
        assert phrase.casefold() in policy.casefold()


def test_new_gold_star_approval_requires_owner_final_v3_eight_dimension_quality_pass():
    audit = (ROOT / "scripts/qa/audit_gold_star_question_families.py").read_text(encoding="utf-8")
    for phrase in (
        "missing owner-final quality_adjudication",
        "PASS_GOLD_STAR_QUALITY_REVIEW",
        "GOLD_STAR_QUALITY_ADMISSION_RUBRIC_V3",
        "quality adjudication must be finalized by Gerald Daquila",
        "quality adjudication must score all eight v2 dimensions",
        "quality assessment preparer must be identified",
        "quality scores do not meet rubric v3 thresholds",
    ):
        assert phrase in audit
