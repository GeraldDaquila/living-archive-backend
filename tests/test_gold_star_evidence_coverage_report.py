import pytest

from scripts.qa.gold_star_evidence_coverage_report import summarize


def rec(bid, **extra):
    base = {
        "benchmark_id": bid,
        "status": "USER_APPROVED_GOLD_STANDARD",
        "subsystem": "guide",
        "reasoning_family": "general",
        "explicit_user_elevation_approval": True,
        "elevation_approval_evidence": "review evidence",
    }
    base.update(extra)
    return base


def test_coverage_is_explicit_missing_by_default_and_grouped():
    registry = {"registry_status": "RECOVERY_IN_PROGRESS", "records": [
        rec("a"), rec("b", subsystem="other", reasoning_family="ethics")
    ]}
    manifest = {"entries": [{
        "benchmark_id": "a",
        "live_api_replay": {"status": "VERIFIED"},
        "browser_ui_observation": {"status": "PARTIAL"},
    }]}
    report = summarize(registry, manifest)
    assert report["approved_gold_star_count"] == 2
    assert report["dimensions"]["live_api_replay"]["VERIFIED"] == 1
    assert report["dimensions"]["live_api_replay"]["MISSING"] == 1
    assert report["dimensions"]["deployed_primary_path"]["MISSING"] == 2
    assert report["dimensions"]["browser_ui_observation"]["PARTIAL"] == 1
    assert report["grouped_coverage"]["guide"]["approved_records"] == 1
    assert report["grouped_coverage"]["reasoning_family:ethics"]["approved_records"] == 1
    assert "does not prove another" in report["authority_note"]


def test_duplicate_registry_and_unknown_or_duplicate_manifest_ids_fail_closed():
    with pytest.raises(ValueError, match="duplicate canonical"):
        summarize({"records": [rec("a"), rec("a")]}, {"entries": []})
    with pytest.raises(ValueError, match="unknown benchmark"):
        summarize({"records": [rec("a")]}, {"entries": [{"benchmark_id": "x"}]})
    with pytest.raises(ValueError, match="duplicate evidence"):
        summarize({"records": [rec("a")]}, {"entries": [
            {"benchmark_id": "a"}, {"benchmark_id": "a"}
        ]})


def test_only_explicitly_approved_registry_records_are_counted():
    registry = {"records": [rec("approved"), rec("candidate", status="CANDIDATE")]}
    report = summarize(registry, {"entries": []})
    assert report["canonical_record_count"] == 2
    assert report["approved_gold_star_count"] == 1
    assert report["registry_admission"]["VERIFIED"] == 1
