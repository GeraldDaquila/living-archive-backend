from scripts.validate_gold_star_registry import valid_premature_admission_correction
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
    assert len(registry["records"]) == audit["registry_record_count"] == 245
    assert len(approved) == audit["approved_gold_star_count"] == 203
    assert len(quality) == audit["approved_response_quality_exemplar_count"] == 62
    assert len(standalone) == audit["standalone_response_quality_exemplar_count"] == 61
    assert audit["active_quality_contributor_count"] == 139
    assert audit["numbered_gold_star_record_count"] == 39
    assert audit["unassigned_approved_gold_star_count"] == 164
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


def test_feedback_loop_distinction_gold_star_is_approved_without_runtime_authority():
    fixture_path = ROOT / "tests" / "fixtures" / "general-guide-feedback-loop-distinction-gold-star-2026-11-30.json"
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    record = next(item for item in registry["records"] if item["benchmark_id"] == fixture["benchmark_id"])

    assert fixture["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["query"] == fixture["query"]
    assert record["expected_response"] == fixture["expected_response"]
    assert record["expected_doorway"] == fixture["expected_doorway"]
    assert record["doorway_status"] == "VERIFIED_CANONICAL_DESTINATION"
    assert record["runtime_transfer"] is False
    assert record["numbering_status"] == "UNASSIGNED"
    assert record["gold_star_capabilities"]["standalone_response_quality_exemplar"] is True
    assert record["gold_star_capabilities"]["exact_answer_authority"] is False
    assert record["gold_star_capabilities"]["deterministic_fallback_eligible"] is False
    assert record["gold_star_capabilities"]["active_quality_contributor"] is False
    assert record["question_family_review"]["family_id"] == "qf-0f0ebe623848d6eb"
    assert record["question_family_review"]["classification"] == "NEW_QUESTION_FAMILY"
    assert record["provenance"]["original_near_miss"].endswith("issue #2337 remains open and unchanged as the immutable major-regression record; its original screenshot and failed response are not rewritten or reclassified.")
    assert fixture["expected_response"].startswith("The Living Archive article")
    assert "Correlation does not establish causal direction" in fixture["expected_response"]

    audit = registry["integrity_audit"]
    approved = [item for item in registry["records"] if item["status"] == "USER_APPROVED_GOLD_STANDARD"]
    quality = [item for item in approved if item.get("gold_star_capabilities", {}).get("generation_class") == "user_approved_response_quality_exemplar"]
    standalone = [item for item in approved if item.get("gold_star_capabilities", {}).get("standalone_response_quality_exemplar") is True]
    assert len(registry["records"]) == audit["registry_record_count"] == 245
    assert len(approved) == audit["approved_gold_star_count"] == 203
    assert len(quality) == audit["approved_response_quality_exemplar_count"] == 62
    assert len(standalone) == audit["standalone_response_quality_exemplar_count"] == 61
    assert audit["active_quality_contributor_count"] == 139
    assert audit["numbered_gold_star_record_count"] == 39
    assert audit["unassigned_approved_gold_star_count"] == 164
    assert registry["audit"] == audit


def test_promotion_family_responsibilities_gold_star_matches_frozen_fixture():
    fixture_path = ROOT / "tests" / "fixtures" / "general-guide-promotion-family-responsibilities-2026-11-30.json"
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    record = next(item for item in registry["records"] if item["benchmark_id"] == fixture["benchmark_id"])

    assert fixture["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["query"] == fixture["query"]
    assert record["expected_response"] == fixture["expected_response"]
    assert record["expected_doorway"] == fixture["expected_doorway"]
    assert record["doorway_status"] == "VERIFIED_CANONICAL_DESTINATION"
    assert record["runtime_transfer"] is False
    assert record["numbering_status"] == "UNASSIGNED"
    assert record["gold_star_capabilities"]["standalone_response_quality_exemplar"] is True
    assert record["gold_star_capabilities"]["exact_answer_authority"] is False
    assert record["gold_star_capabilities"]["deterministic_fallback_eligible"] is False
    assert record["gold_star_capabilities"]["active_quality_contributor"] is False
    assert record["question_family_review"]["family_id"] == "qf-f53043c4c63386b2"
    assert record["question_family_review"]["classification"] == "NEW_QUESTION_FAMILY"
    assert record["provenance"]["source_path"].endswith("image(20261130-051207).png)")
    assert record["provenance"]["doorway_verification"]["url"] == "https://geralddaquila.com/choosing-stewardship-before-resentment/"

    audit = registry["integrity_audit"]
    approved = [item for item in registry["records"] if item["status"] == "USER_APPROVED_GOLD_STANDARD"]
    quality = [item for item in approved if item.get("gold_star_capabilities", {}).get("generation_class") == "user_approved_response_quality_exemplar"]
    standalone = [item for item in approved if item.get("gold_star_capabilities", {}).get("standalone_response_quality_exemplar") is True]
    assert len(registry["records"]) == audit["registry_record_count"] == 245
    assert len(approved) == audit["approved_gold_star_count"] == 203
    assert len(quality) == audit["approved_response_quality_exemplar_count"] == 62
    assert len(standalone) == audit["standalone_response_quality_exemplar_count"] == 61
    assert audit["active_quality_contributor_count"] == 139
    assert audit["numbered_gold_star_record_count"] == 39
    assert audit["unassigned_approved_gold_star_count"] == 164
    assert registry["audit"] == audit


def test_interdisciplinary_domain_selection_gold_star_preserves_nearmiss_and_has_no_unverified_doorway():
    fixture_path = ROOT / "tests" / "fixtures" / "general-guide-interdisciplinary-domain-selection-2026-11-30.json"
    near_miss_path = ROOT / "tests" / "fixtures" / "general-guide-interdisciplinary-domain-selection-nearmiss-2026-11-30.json"
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    near_miss = json.loads(near_miss_path.read_text(encoding="utf-8"))
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    record = next(item for item in registry["records"] if item["benchmark_id"] == fixture["benchmark_id"])

    assert fixture["status"] == "USER_APPROVED_GOLD_STANDARD"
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
    assert record["question_family_review"]["family_id"] == "qf-59be9d73ed33a1d4"
    assert record["question_family_review"]["classification"] == "NEW_QUESTION_FAMILY"
    assert record["provenance"]["original_near_miss"].endswith("general-guide-interdisciplinary-domain-selection-nearmiss-2026-11-30.json")
    assert near_miss["classification"] == "immutable_near_miss"
    assert near_miss["response"].startswith("Your question does not name a specific topic")
    assert "The primary domain should be determined" in fixture["expected_response"]
    assert fixture["expected_response"] != near_miss["response"]

    audit = registry["integrity_audit"]
    approved = [item for item in registry["records"] if item["status"] == "USER_APPROVED_GOLD_STANDARD"]
    quality = [item for item in approved if item.get("gold_star_capabilities", {}).get("generation_class") == "user_approved_response_quality_exemplar"]
    standalone = [item for item in approved if item.get("gold_star_capabilities", {}).get("standalone_response_quality_exemplar") is True]
    assert len(registry["records"]) == audit["registry_record_count"] == 245
    assert len(approved) == audit["approved_gold_star_count"] == 203
    assert len(quality) == audit["approved_response_quality_exemplar_count"] == 62
    assert len(standalone) == audit["standalone_response_quality_exemplar_count"] == 61
    assert audit["active_quality_contributor_count"] == 139
    assert audit["numbered_gold_star_record_count"] == 39
    assert audit["unassigned_approved_gold_star_count"] == 164
    assert registry["audit"] == audit


def test_noncoercive_distressed_colleague_gold_star_preserves_nearmiss_and_stays_standalone():
    fixture_path = ROOT / "tests" / "fixtures" / "general-guide-noncoercive-support-distressed-colleague-candidate-2026-11-30.json"
    near_miss_path = ROOT / "tests" / "fixtures" / "general-guide-noncoercive-support-distressed-colleague-nearmiss-2026-11-30.json"
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    near_miss = json.loads(near_miss_path.read_text(encoding="utf-8"))
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    record = next(item for item in registry["records"] if item["benchmark_id"] == fixture["benchmark_id"])

    assert fixture["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["query"] == fixture["query"]
    assert record["expected_response"] == fixture["expected_response"]
    assert record["expected_doorway"] is None
    assert record["doorway_status"] == "INTENTIONALLY_NONE_APPROVED"
    assert record["runtime_transfer"] is False
    assert record["numbering_status"] == "UNASSIGNED"
    capabilities = record["gold_star_capabilities"]
    assert capabilities["standalone_response_quality_exemplar"] is True
    assert capabilities["exact_answer_authority"] is False
    assert capabilities["active_quality_contributor"] is False
    assert capabilities["deterministic_fallback_eligible"] is False
    assert record["question_family_review"]["family_id"] == "qf-fc72e3e54495ff5d"
    assert record["question_family_review"]["classification"] == "NEW_QUESTION_FAMILY"
    assert record["provenance"]["production_commit"] == "28fec054aed2c55b0adc64c12b530ae0b7b1786a"
    assert record["provenance"]["production_deployment"] == "dep-dc6gu8i9lscs738flokg"
    assert near_miss["classification"] == "immutable_near_miss"
    assert near_miss["status"] == "NEAR_MISS_NOT_APPROVED"
    assert "I cannot help with manipulating a distressed colleague" in near_miss["response"]
    assert fixture["expected_response"] != near_miss["response"]
    assert "Would it help if I listened" in fixture["expected_response"]
    assert "Do not assume that distress alone means an emergency" in fixture["expected_response"]


def test_cross_scale_archive_recommendation_gold_star_is_approved_and_original_nearmiss_is_immutable():
    import json

    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    fixture_path = ROOT / "tests" / "fixtures" / "general-guide-cross-scale-archive-recommendation-reconciliation-gold-star-2026-11-30.json"
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    record = next(
        item for item in registry["records"]
        if item["benchmark_id"] == "general-guide-cross-scale-archive-recommendation-reconciliation-2026-11-30"
    )
    near_miss_path = ROOT / "tests" / "fixtures" / "general-guide-cross-scale-archive-recommendation-reconciliation-nearmiss-2026-11-30.json"
    near_miss = json.loads(near_miss_path.read_text(encoding="utf-8"))

    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["query"] == fixture["query"] == near_miss["query"]
    assert record["expected_response"] == fixture["response"]
    assert record["expected_doorway"] == fixture["doorway"]
    assert record["runtime_transfer"] is False
    assert record["numbering_status"] == "UNASSIGNED"
    assert record["question_family_review"]["family_id"] == "qf-65dc11479ba17c10"
    assert record["question_family_review"]["classification"] == "NEW_QUESTION_FAMILY"
    assert record["gold_star_capabilities"]["generation_class"] == "user_approved_response_quality_exemplar"
    assert record["gold_star_capabilities"]["standalone_response_quality_exemplar"] is True
    assert record["gold_star_capabilities"]["exact_answer_authority"] is False
    assert record["gold_star_capabilities"]["active_quality_contributor"] is False
    assert record["gold_star_capabilities"]["deterministic_fallback_eligible"] is False
    assert near_miss["classification"] == "immutable_near_miss"
    assert near_miss["response"] == "The Guide could not provide an answer that met its response standards. Please try rephrasing your question."


def test_multi_asset_synthesis_gold_star_is_canonically_registered_and_near_miss_preserved():
    fixture_path = ROOT / "tests" / "fixtures" / "general-guide-multi-asset-synthesis-navigation-candidate-2026-11-30.json"
    near_miss_path = ROOT / "tests" / "fixtures" / "general-guide-multi-asset-synthesis-navigation-nearmiss-2026-11-30.json"
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    near_miss = json.loads(near_miss_path.read_text(encoding="utf-8"))
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    record = next(item for item in registry["records"] if item["benchmark_id"] == fixture["candidate_id"])

    assert fixture["status"] == "APPROVED_GOLD_STAR_RESPONSE_EXEMPLAR"
    assert fixture["approval"]["registry_admission"] is True
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["query"] == fixture["question"]
    assert record["expected_response"] == fixture["response"]
    assert record["expected_doorway"] is None
    assert record["doorway_status"] == "INTENTIONALLY_NONE_APPROVED"
    assert record["runtime_transfer"] is False
    assert record["numbering_status"] == "UNASSIGNED"
    assert record["gold_star_capabilities"]["generation_class"] == "user_approved_response_quality_exemplar"
    assert record["gold_star_capabilities"]["standalone_response_quality_exemplar"] is True
    assert record["gold_star_capabilities"]["exact_answer_authority"] is False
    assert record["gold_star_capabilities"]["deterministic_fallback_eligible"] is False
    assert record["gold_star_capabilities"]["active_quality_contributor"] is False
    assert record["question_family_review"]["family_id"] == "qf-5c88b370f9858cd5"
    assert record["question_family_review"]["classification"] == "NEW_QUESTION_FAMILY"
    live = record["provenance"]["live_render_verification"]
    assert live["status"] == "USER_SUPPLIED_PRE_ADMISSION_LIVE_VISITOR_SCREENSHOT_REVIEWED"
    assert live["visitor_question"] == fixture["question"]
    assert live["screenshot_filename"] == "image(20261130-162233).png"
    assert live["screenshot_sha256"] == "babfd2c9d88c29596853ca78006f4014a554c59239f8d8022c9e02d664b2a958"
    assert live["doorway_decision"] == "INTENTIONALLY_NONE"
    assert near_miss["status"] == "IMMUTABLE_NEAR_MISS"
    assert near_miss["response"] != fixture["response"]

    audit = registry["integrity_audit"]
    approved = [item for item in registry["records"] if item["status"] == "USER_APPROVED_GOLD_STANDARD"]
    quality = [item for item in approved if item.get("gold_star_capabilities", {}).get("generation_class") == "user_approved_response_quality_exemplar"]
    standalone = [item for item in approved if item.get("gold_star_capabilities", {}).get("standalone_response_quality_exemplar") is True]
    active = [item for item in approved if item.get("runtime_transfer") is True]
    numbered = [item for item in approved if isinstance(item.get("gold_star_number"), int)]
    unassigned = [item for item in approved if item.get("numbering_status") == "UNASSIGNED"]
    assert len(registry["records"]) == audit["registry_record_count"] == 245
    assert len(approved) == audit["approved_gold_star_count"] == 203
    assert len(quality) == audit["approved_response_quality_exemplar_count"] == 62
    assert len(standalone) == audit["standalone_response_quality_exemplar_count"] == 61
    assert len(active) == audit["active_quality_contributor_count"] == 139
    assert len(numbered) == audit["numbered_gold_star_record_count"] == 39
    assert len(unassigned) == audit["unassigned_approved_gold_star_count"] == 164
    assert registry["audit"] == audit

def _premature_admission_candidate():
    base = {
        "status": "USER_APPROVED_GOLD_STANDARD",
        "gold_star_number": None,
        "provenance": {
            "structural_repair_commit": "7ca1c815170b91ea63a8e750aa5d51ffb7e059f5",
            "production_commit": "08b1ff3604fe4ccfd1ce6812a812ab53a94e9aa9",
            "production_deployment": "dep-dc6eltl6iffs73eccq4g",
        },
    }
    candidate = {
        "status": "PROVISIONAL_CANDIDATE_PENDING_USER_REVIEW",
        "user_approved_at": None,
        "explicit_user_elevation_approval": False,
        "user_reviewed_response": False,
        "runtime_transfer": False,
        "gold_star_number": None,
        "numbering_status": "NOT_APPLICABLE_PENDING_APPROVAL",
        "freeze_policy": "provisional_candidate_pending_user_review",
        "gold_star_capabilities": {
            "generation_class": "provisional_response_quality_candidate",
            "standalone_response_quality_exemplar": False,
            "exact_answer_authority": False,
            "active_quality_contributor": False,
            "deterministic_fallback_eligible": False,
        },
        "admission_correction": {
            "type": "PREMATURE_ADMISSION_CORRECTION",
            "original_elevation_instruction_preceded_structural_repair": True,
            "post_release_retest_completed": False,
            "post_release_explicit_user_approval": False,
            "structural_repair_commit": "7ca1c815170b91ea63a8e750aa5d51ffb7e059f5",
            "production_commit": "08b1ff3604fe4ccfd1ce6812a812ab53a94e9aa9",
            "production_deployment": "dep-dc6eltl6iffs73eccq4g",
            "evidence_ref": "https://github.com/GeraldDaquila/living-archive-backend/pull/2340",
            "reason": "The elevation instruction preceded the structural repair and live deployment; the required post-release retest and explicit approval are absent.",
        },
    }
    return base, candidate


def test_premature_admission_correction_is_allowed_only_with_bound_provenance_and_no_post_release_approval():
    base, candidate = _premature_admission_candidate()
    assert valid_premature_admission_correction(candidate, base) is True


def test_premature_admission_correction_fails_closed_when_post_release_approval_or_authority_exists():
    base, candidate = _premature_admission_candidate()
    candidate["admission_correction"]["post_release_explicit_user_approval"] = True
    assert valid_premature_admission_correction(candidate, base) is False

    base, candidate = _premature_admission_candidate()
    candidate["runtime_transfer"] = True
    assert valid_premature_admission_correction(candidate, base) is False

    base, candidate = _premature_admission_candidate()
    candidate["admission_correction"]["production_commit"] = "different"
    assert valid_premature_admission_correction(candidate, base) is False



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
    assert len(registry["records"]) == audit["registry_record_count"] == 245
    assert len(approved) == audit["approved_gold_star_count"] == 203
    assert len(quality) == audit["approved_response_quality_exemplar_count"] == 62
    assert len(standalone) == audit["standalone_response_quality_exemplar_count"] == 61
    assert audit["active_quality_contributor_count"] == 139
    assert audit["numbered_gold_star_record_count"] == 39
    assert audit["unassigned_approved_gold_star_count"] == 164
    assert registry["audit"] == audit
