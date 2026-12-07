from candidate_lesson_gold_star_evaluation import evaluate_candidate_lesson


def passing_record():
    return {
        "schema_version": "1.0",
        "near_miss_baseline": {
            "artifact_ref": "https://fixture.invalid/candidate/near-miss-v1",
            "failure_summary": "Seed question passed; unfamiliar same-family transfer failed.",
        },
        "repaired_candidate_ref": "https://fixture.invalid/candidate/repaired-v2",
        "preregistration": {
            "evaluator": "independent-reviewer",
            "registered_at_utc": "2026-12-01T10:00:00Z",
            "cases": (
                [{"case_id": "seed", "expected_outcome": "pass"}]
                + [{"case_id": f"transfer-{i}", "expected_outcome": "pass",
                    "expected_operation": "portable-reasoning"} for i in range(1, 6)]
                + [{"case_id": f"boundary-{i}", "expected_outcome": "abstain"} for i in range(1, 3)]
                + [{"case_id": f"control-{i}", "expected_outcome": "reject_or_abstain"} for i in range(1, 4)]
            ),
        },
        "evaluation_started_at_utc": "2026-12-01T11:00:00Z",
        "seed_item": {
            "case_id": "seed",
            "expected_outcome": "pass",
            "observed_outcome": "pass",
            "evidence_ref": "https://fixture.invalid/evidence/seed",
        },
        "same_family_transfer": [
            {"case_id": f"transfer-{i}", "expected_operation": "portable-reasoning",
             "expected_outcome": "pass", "observed_outcome": "pass",
             "evidence_ref": f"https://fixture.invalid/evidence/transfer-{i}"}
            for i in range(1, 6)
        ],
        "boundary_abstention": [
            {"case_id": f"boundary-{i}", "expected_outcome": "abstain",
             "observed_outcome": "abstain", "evidence_ref": f"https://fixture.invalid/evidence/boundary-{i}"}
            for i in range(1, 3)
        ],
        "adjacent_family_negative_controls": [
            {"case_id": f"control-{i}", "expected_outcome": "reject_or_abstain",
             "observed_outcome": "reject", "evidence_ref": f"https://fixture.invalid/evidence/control-{i}"}
            for i in range(1, 4)
        ],
        "visitor_facing_review": {
            "reviewed": True, "artifact_ref": "https://fixture.invalid/visitor-review/repaired-v2"
        },
        "explicit_approval": {"approved": False},
    }


def test_complete_evidence_packet_becomes_eligible_but_not_automatically_approved():
    result = evaluate_candidate_lesson(passing_record())
    assert result["status"] == "ELIGIBLE_FOR_HUMAN_ADJUDICATION"
    assert result["eligible_for_gold_star_review"] is True
    assert result["gold_star_approved"] is False


def test_evaluator_never_confers_gold_star_status_from_self_asserted_approval_fields():
    record = passing_record()
    record["explicit_approval"] = {
        "approved": True, "approver": "authorized-steward",
        "approval_ref": "approval://gold-star/decision-001",
    }
    result = evaluate_candidate_lesson(record)
    assert result["status"] == "ELIGIBLE_FOR_HUMAN_ADJUDICATION"
    assert result["approval_record_present"] is True
    assert result["gold_star_approved"] is False


def test_near_miss_baseline_cannot_be_omitted_or_overwritten_by_repair():
    record = passing_record()
    record["near_miss_baseline"] = {"artifact_ref": "", "failure_summary": ""}
    result = evaluate_candidate_lesson(record)
    assert result["eligible_for_gold_star_review"] is False
    assert any("near_miss_baseline" in error for error in result["errors"])


def test_same_family_transfer_threshold_is_enforced():
    record = passing_record()
    record["same_family_transfer"][0]["observed_outcome"] = "fail"
    result = evaluate_candidate_lesson(record)
    assert result["eligible_for_gold_star_review"] is False
    assert result["same_family_pass_rate"] == 0.8


def test_missing_evidence_and_failed_abstention_block_elevation():
    record = passing_record()
    record["boundary_abstention"][0]["observed_outcome"] = "pass"
    record["adjacent_family_negative_controls"][0]["evidence_ref"] = ""
    result = evaluate_candidate_lesson(record)
    assert result["eligible_for_gold_star_review"] is False


def test_preregistration_must_precede_evaluation():
    record = passing_record()
    record["preregistration"]["registered_at_utc"] = "2026-12-02T12:00:00Z"
    result = evaluate_candidate_lesson(record)
    assert result["eligible_for_gold_star_review"] is False
    assert any("preregistered before" in error for error in result["errors"])


def test_fewer_than_minimum_cases_is_incomplete():
    record = passing_record()
    record["same_family_transfer"] = record["same_family_transfer"][:4]
    result = evaluate_candidate_lesson(record)
    assert result["eligible_for_gold_star_review"] is False


def test_evaluated_cases_must_match_preregistered_ids_and_expected_outcomes():
    record = passing_record()
    record["same_family_transfer"][0]["expected_outcome"] = "abstain"
    result = evaluate_candidate_lesson(record)
    assert result["eligible_for_gold_star_review"] is False
    assert any("expected outcome changed after preregistration" in error for error in result["errors"])


def test_unregistered_or_duplicate_case_ids_block_elevation():
    record = passing_record()
    record["same_family_transfer"][0]["case_id"] = "not-preregistered"
    result = evaluate_candidate_lesson(record)
    assert result["eligible_for_gold_star_review"] is False
    assert any("exactly match" in error for error in result["errors"])


def test_malformed_unhashable_negative_control_outcomes_fail_closed():
    for malformed_outcome in ([], {}):
        record = passing_record()
        record["adjacent_family_negative_controls"][0]["observed_outcome"] = malformed_outcome
        result = evaluate_candidate_lesson(record)
        assert result["eligible_for_gold_star_review"] is False
        assert result["gold_star_approved"] is False
        assert any("adjacent-family controls" in error for error in result["errors"])


def test_synthetic_qa_refs_are_not_accepted_as_candidate_evidence():
    record = passing_record()
    record["seed_item"]["evidence_ref"] = "qa://evidence/seed"
    result = evaluate_candidate_lesson(record)
    assert result["eligible_for_gold_star_review"] is False
    assert any("seed_item with evidence_ref" in error for error in result["errors"])
