from scripts.validate_two_stage_approval import validate

SHA = "a" * 40


def valid_packet():
    return {
        "protocol_version": "1.0",
        "change_id": "test-change-001",
        "stage1_change_approval": {
            "decision": "APPROVE_CHANGE", "owner": "GeraldDaquila",
            "timestamp": "2026-12-10T10:00:00+08:00", "approved_artifact_sha": SHA,
        },
        "bake": {
            "application_sha": SHA, "build_id": "validation-build-1",
            "environment": "candidate-staging", "visitor_query": "test query",
            "visitor_route": "/api/query", "evidence_ref": "capture:test-001",
            "registry_source_sha": SHA, "projection_sha": SHA,
        },
        "stage2_outcome_acceptance": {
            "decision": "ACCEPT_OUTCOME", "owner": "GeraldDaquila",
            "timestamp": "2026-12-10T11:00:00+08:00",
            "accepted_application_sha": SHA, "accepted_build_id": "validation-build-1",
            "accepted_evidence_ref": "capture:test-001", "outcome_notes": "Reviewed visitor result.",
        },
    }


def test_two_stage_packet_passes_when_artifact_and_evidence_match():
    assert validate(valid_packet()) == []


def test_missing_stage_two_approval_fails_closed():
    packet = valid_packet()
    packet["stage2_outcome_acceptance"]["decision"] = "PENDING"
    assert any("Stage 2 decision" in item for item in validate(packet))


def test_stage_two_cannot_accept_different_baked_commit():
    packet = valid_packet()
    packet["stage2_outcome_acceptance"]["accepted_application_sha"] = "b" * 40
    assert any("accepted application SHA" in item for item in validate(packet))


def test_bake_must_match_stage_one_approved_artifact():
    packet = valid_packet()
    packet["bake"]["application_sha"] = "b" * 40
    assert any("must equal Stage 1" in item for item in validate(packet))


def test_stage_two_evidence_must_match_baked_evidence():
    packet = valid_packet()
    packet["stage2_outcome_acceptance"]["accepted_evidence_ref"] = "capture:other"
    assert any("accepted evidence" in item for item in validate(packet))


def test_stage_one_approval_is_not_enough_to_pass():
    packet = valid_packet()
    packet.pop("stage2_outcome_acceptance")
    errors = validate(packet)
    assert errors
    assert any("stage2_outcome_acceptance" in item for item in errors)
