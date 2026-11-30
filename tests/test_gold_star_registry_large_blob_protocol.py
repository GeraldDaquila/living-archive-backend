import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs" / "qa" / "gold_standard_registry.json"
FIXTURE = ROOT / "tests" / "fixtures" / "general-guide-nonprofit-mission-care-operational-capacity-2026-11-28.json"
RUNBOOK = ROOT / "docs" / "qa" / "GOLD_STAR_REGISTRY_LARGE_FILE_OPERATIONS.md"
BENCHMARK_ID = "general-guide-nonprofit-mission-care-operational-capacity-2026-11-28"


def test_canonical_registry_and_fixture_reconcile_for_nonprofit_gold_star():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    records = registry["records"]
    ids = [record["benchmark_id"] for record in records]
    approved = [record for record in records if record.get("status") == "USER_APPROVED_GOLD_STANDARD"]
    active = [record for record in approved if record.get("runtime_transfer") is True]
    response_quality = [
        record for record in approved
        if record.get("gold_star_capabilities", {}).get("generation_class")
        == "user_approved_response_quality_exemplar"
    ]
    standalone = [
        record for record in approved
        if record.get("gold_star_capabilities", {}).get("standalone_response_quality_exemplar") is True
    ]
    numbered = [record for record in approved if isinstance(record.get("gold_star_number"), int)]
    unassigned = [record for record in approved if record.get("numbering_status") == "UNASSIGNED"]
    audit = registry["integrity_audit"]
    assert registry["audit"] == audit, "Canonical audit mirrors must remain synchronized."

    assert len(ids) == len(set(ids)), "Canonical benchmark IDs must be unique."
    assert len(records) == audit["registry_record_count"]
    assert len(approved) == audit["approved_gold_star_count"]
    assert len(active) == audit["active_quality_contributor_count"]
    assert len(response_quality) == audit["approved_response_quality_exemplar_count"]
    assert len(numbered) == audit["numbered_gold_star_record_count"]
    assert len(unassigned) == audit["unassigned_approved_gold_star_count"]
    assert len(standalone) == audit["standalone_response_quality_exemplar_count"]

    record = next(record for record in approved if record["benchmark_id"] == BENCHMARK_ID)
    assert record["expected_response"] == fixture["expected_response"]
    assert record["query"] == fixture["query"]
    assert record["runtime_transfer"] is False
    assert record["numbering_status"] == "UNASSIGNED"
    assert record["gold_star_capabilities"]["exact_answer_authority"] is False
    assert record["gold_star_capabilities"]["deterministic_fallback_eligible"] is False
    assert record["gold_star_capabilities"]["active_quality_contributor"] is False
    assert record["gold_star_capabilities"]["standalone_response_quality_exemplar"] is True
    assert record["doorway_status"] == "NOT_EVALUATED"
    assert record["expected_doorway"] is None

    doorway_fixture = json.loads(
        (ROOT / "tests/fixtures/general-guide-nonprofit-mission-care-operational-capacity-doorway-2026-11-28.json").read_text(encoding="utf-8")
    )
    doorway_record = next(item for item in approved if item["benchmark_id"] == doorway_fixture["benchmark_id"])
    assert doorway_record["expected_response"] == doorway_fixture["expected_response"]
    assert doorway_record["expected_doorway"] == doorway_fixture["expected_doorway"]
    assert doorway_record["doorway_status"] == "NOT_EVALUATED"
    assert doorway_record["expected_doorway"] is None
    assert doorway_record["runtime_transfer"] is False
    assert doorway_record["numbering_status"] == "UNASSIGNED"


def test_cultural_symbol_interpretation_gold_star_is_approved_and_near_miss_remains_immutable():
    fixture_path = ROOT / "tests" / "fixtures" / "general-guide-cultural-symbol-interpretation-gold-star-2026-11-30.json"
    near_miss_path = ROOT / "tests" / "fixtures" / "general-guide-cultural-symbol-interpretation-nearmiss-2026-11-30.json"
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    near_miss = json.loads(near_miss_path.read_text(encoding="utf-8"))
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    record = next(item for item in registry["records"] if item["benchmark_id"] == fixture["benchmark_id"])

    assert fixture["disposition"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["query"] == fixture["query"]
    assert record["expected_response"] == fixture["expected_response"]
    assert record["expected_doorway"] is None
    assert record["doorway_status"] == "INTENTIONALLY_NONE_APPROVED"
    assert record["runtime_transfer"] is False
    assert record["numbering_status"] == "UNASSIGNED"
    assert record["gold_star_capabilities"]["standalone_response_quality_exemplar"] is True
    assert record["gold_star_capabilities"]["exact_answer_authority"] is False
    assert record["gold_star_capabilities"]["deterministic_fallback_eligible"] is False
    assert record["gold_star_capabilities"]["active_quality_contributor"] is False
    assert record["question_family_review"]["family_id"] == "qf-f269da5c17efaca5"
    assert near_miss["classification"] == "immutable_near_miss"
    assert near_miss["response"].startswith("A community’s shared cultural symbol carries meaning shaped by lived experience")
    assert near_miss["assessment"]["score"] == 8.8
    assert fixture["expected_response"] != near_miss["response"]

    audit = registry["integrity_audit"]
    approved = [item for item in registry["records"] if item["status"] == "USER_APPROVED_GOLD_STANDARD"]
    quality = [item for item in approved if item.get("gold_star_capabilities", {}).get("generation_class") == "user_approved_response_quality_exemplar"]
    standalone = [item for item in approved if item.get("gold_star_capabilities", {}).get("standalone_response_quality_exemplar") is True]
    assert len(registry["records"]) == audit["registry_record_count"] == 235
    assert len(approved) == audit["approved_gold_star_count"] == 194
    assert len(quality) == audit["approved_response_quality_exemplar_count"] == 53
    assert len(standalone) == audit["standalone_response_quality_exemplar_count"] == 52
    assert audit["active_quality_contributor_count"] == 139
    assert audit["numbered_gold_star_record_count"] == 39
    assert audit["unassigned_approved_gold_star_count"] == 155
    assert registry["audit"] == audit


def test_large_registry_git_database_runbook_is_present_and_complete():
    guide = RUNBOOK.read_text(encoding="utf-8")
    for required in (
        "fetch_blob",
        "create_blob",
        "create_tree",
        "create_commit",
        "update_ref",
        "expected_sha",
        "force=false",
        "sole authoritative",
        "Never split the authoritative registry",
        "Never use a stale blob SHA or branch head",
    ):
        assert required in guide


def test_cultural_symbol_interpretation_remains_candidate_until_user_approves_live_response():
    candidate_path = ROOT / "tests" / "fixtures" / "general-guide-cultural-symbol-interpretation-candidate-2026-11-30.json"
    near_miss_path = ROOT / "tests" / "fixtures" / "general-guide-cultural-symbol-interpretation-nearmiss-2026-11-30.json"
    candidate = json.loads(candidate_path.read_text(encoding="utf-8"))
    near_miss = json.loads(near_miss_path.read_text(encoding="utf-8"))
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    record = next(item for item in registry["records"] if item["benchmark_id"] == candidate["benchmark_id"])
    approved_ids = {item["benchmark_id"] for item in registry["records"] if item.get("status") == "USER_APPROVED_GOLD_STANDARD"}

    assert candidate["disposition"] == "PROVISIONAL_CANDIDATE_PENDING_USER_REVIEW"
    assert record["status"] == "PROVISIONAL_CANDIDATE_PENDING_USER_REVIEW"
    assert record["explicit_user_elevation_approval"] is False
    assert record["user_reviewed_response"] is False
    assert record["numbering_status"] == "NOT_APPLICABLE_PENDING_APPROVAL"
    assert record["runtime_transfer"] is False
    assert record["gold_star_capabilities"]["standalone_response_quality_exemplar"] is False
    assert record["gold_star_capabilities"]["exact_answer_authority"] is False
    assert record["gold_star_capabilities"]["deterministic_fallback_eligible"] is False
    assert record["gold_star_capabilities"]["active_quality_contributor"] is False
    assert candidate["gold_star"]["approved"] is False
    assert candidate["gold_star"]["display_serial"] is None
    assert record["benchmark_id"] not in approved_ids
    assert near_miss["classification"] == "immutable_near_miss"
    assert near_miss["response"].startswith("A community’s shared cultural symbol carries meaning shaped by lived experience")
    assert near_miss["assessment"]["score"] == 8.8
    assert candidate["expected_response"] != near_miss["response"]

    audit = registry["integrity_audit"]
    approved = [item for item in registry["records"] if item["status"] == "USER_APPROVED_GOLD_STANDARD"]
    quality = [item for item in approved if item.get("gold_star_capabilities", {}).get("generation_class") == "user_approved_response_quality_exemplar"]
    standalone = [item for item in approved if item.get("gold_star_capabilities", {}).get("standalone_response_quality_exemplar") is True]
    assert len(registry["records"]) == audit["registry_record_count"] == 235
    assert len(approved) == audit["approved_gold_star_count"] == 193
    assert len(quality) == audit["approved_response_quality_exemplar_count"] == 52
    assert len(standalone) == audit["standalone_response_quality_exemplar_count"] == 51
    assert audit["active_quality_contributor_count"] == 139
    assert audit["numbered_gold_star_record_count"] == 39
    assert audit["unassigned_approved_gold_star_count"] == 154
    assert registry["audit"] == audit
