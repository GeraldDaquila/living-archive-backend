import json
from pathlib import Path

import pytest

from scripts.qa.lookup_gold_star_evidence import (
    build_index,
    lookup,
    list_approved,
    normalize_question,
    sha256_text,
)


def _record(benchmark_id="gold-1", **overrides):
    record = {
        "benchmark_id": benchmark_id,
        "status": "USER_APPROVED_GOLD_STANDARD",
        "subsystem": "general-purpose-guide",
        "gold_star_number": 7,
        "numbering_status": "ASSIGNED",
        "query": "How should a community balance liberty and shared obligations?",
        "expected_response": "Preserve agency while making reciprocal duties explicit.",
        "explicit_user_elevation_approval": True,
        "elevation_approval_evidence": "User explicitly approved in review thread #77.",
        "provenance": {
            "source_ref": "https://github.com/example/repo/pull/77",
            "source_path": "tests/fixtures/gold-1.json",
        },
        "freeze_policy": "immutable_user_approved_gold_standard",
    }
    record.update(overrides)
    return record


def _index(records, manifest=None):
    registry = {"registry_id": "test", "schema_version": "1", "registry_status": "RECOVERY_IN_PROGRESS", "records": records}
    raw = json.dumps(registry, ensure_ascii=False).encode()
    return build_index(registry, raw, manifest or {"entries": []}, "abc123")


def test_lookup_by_immutable_id_returns_exact_query_answer_and_fingerprints():
    index = _index([_record()])
    result = lookup(index, benchmark_id="gold-1")[0]
    assert result["query"] == "How should a community balance liberty and shared obligations?"
    assert result["expected_response"] == "Preserve agency while making reciprocal duties explicit."
    assert result["query_sha256"] == sha256_text(result["query"])
    assert result["expected_response_sha256"] == sha256_text(result["expected_response"])
    assert result["acceptance"]["user_approval"]["status"] == "VERIFIED"
    assert result["acceptance"]["registry_admission"]["status"] == "VERIFIED"


def test_exact_query_search_normalizes_for_discovery_but_returns_original():
    index = _index([_record()])
    found = lookup(index, query="  HOW SHOULD A COMMUNITY BALANCE LIBERTY AND SHARED OBLIGATIONS?  ")
    assert len(found) == 1
    assert found[0]["query"] == _record()["query"]
    assert normalize_question(found[0]["query"]) == normalize_question("HOW SHOULD A COMMUNITY BALANCE LIBERTY AND SHARED OBLIGATIONS?")


def test_contains_search_can_return_multiple_without_selecting_one():
    index = _index([
        _record("gold-1"),
        _record("gold-2", query="How should liberty relate to shared obligations?"),
    ])
    found = lookup(index, contains="shared obligations")
    assert {item["benchmark_id"] for item in found} == {"gold-1", "gold-2"}


def test_duplicate_canonical_ids_fail_closed():
    with pytest.raises(ValueError, match="duplicate canonical benchmark_id"):
        _index([_record(), _record()])


def test_manifest_unknown_or_duplicate_ids_fail_closed():
    with pytest.raises(ValueError, match="unknown benchmark_id"):
        _index([_record()], {"entries": [{"benchmark_id": "not-in-registry"}]})
    with pytest.raises(ValueError, match="duplicate evidence manifest benchmark_id"):
        _index([_record()], {"entries": [
            {"benchmark_id": "gold-1"}, {"benchmark_id": "gold-1"}
        ]})


def test_verified_live_replay_requires_complete_identity_and_artifact_reference():
    incomplete = {
        "entries": [{
            "benchmark_id": "gold-1",
            "live_api_replay": {
                "status": "VERIFIED",
                "evidence_refs": ["workflow://run/123"],
                "request_id": "req-1",
            },
        }]
    }
    with pytest.raises(ValueError, match="missing captured_at_utc"):
        _index([_record()], incomplete)


def test_verified_browser_observation_requires_timestamp_hash_and_reference():
    incomplete = {
        "entries": [{
            "benchmark_id": "gold-1",
            "browser_ui_observation": {
                "status": "VERIFIED",
                "evidence_refs": ["artifact://screenshot"],
                "observed_at_utc": "2026-12-01T00:00:00Z",
            },
        }]
    }
    with pytest.raises(ValueError, match="missing screenshot_sha256"):
        _index([_record()], incomplete)


def test_live_replay_and_browser_observation_are_missing_by_default():
    result = lookup(_index([_record()]), benchmark_id="gold-1")[0]
    assert result["acceptance"]["live_api_replay"]["status"] == "MISSING"
    assert result["acceptance"]["deployed_primary_path"]["status"] == "MISSING"
    assert result["acceptance"]["browser_ui_observation"]["status"] == "MISSING"


def test_reconstruction_or_unapproved_record_does_not_become_approved_answer():
    record = _record(
        status="USER_CONFIRMED_RECONSTRUCTION_NOT_HISTORICAL_EXACT",
        expected_response=None,
        reconstruction_candidate_response="A reconstructed answer, not historical.",
        explicit_user_elevation_approval=True,
        elevation_approval_evidence="Approval evidence is not admission authority.",
    )
    result = lookup(_index([record]), benchmark_id="gold-1")[0]
    assert result["expected_response"] is None
    assert result["canonical_answer_status"] == "NOT_APPROVED"
    assert result["acceptance"]["user_approval"]["status"] == "MISSING"
    assert result["acceptance"]["registry_admission"]["status"] == "PARTIAL"


def test_registry_byte_hash_is_stable_and_pinned_to_source_bytes():
    index = _index([_record()])
    assert index["registry_sha256"] == sha256_text(json.dumps({
        "registry_id": "test", "schema_version": "1",
        "registry_status": "RECOVERY_IN_PROGRESS", "records": [_record()]
    }, ensure_ascii=False).encode().decode())


def test_query_lookup_returns_no_match_instead_of_fuzzy_guess():
    assert lookup(_index([_record()]), query="How do I find the right answer?") == []


def test_approved_catalog_lists_all_and_only_approved_records_by_immutable_id():
    index = _index([
        _record("approved-1"),
        _record("approved-2", query="How should we share responsibility?"),
        _record("pending-1", status="CANDIDATE"),
    ])
    listed = list_approved(index)
    assert {item["benchmark_id"] for item in listed} == {"approved-1", "approved-2"}
    assert all(item["query"] for item in listed)
