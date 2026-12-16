"""Contract tests for the fail-closed two-stage owner approval validator."""
import importlib.util
from pathlib import Path

MODULE = Path(__file__).parents[1] / "scripts" / "validate_two_stage_approval.py"
spec = importlib.util.spec_from_file_location("approval_validator", MODULE)
validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)


def valid_packet():
    sha = "a" * 40
    return {
        "protocol_version": "1.0",
        "change_id": "GS-TEST-01",
        "stage1_change_approval": {
            "decision": "APPROVE_CHANGE", "owner": "Gerald Daquila",
            "timestamp": "2026-12-11T08:00:00Z", "approved_artifact_sha": sha,
        },
        "bake": {
            "application_sha": sha, "build_id": "render-build-123",
            "environment": "staging", "visitor_query": "test query",
            "visitor_route": "/api/query", "evidence_ref": "evidence://capture/1",
            "registry_source_sha": sha, "projection_sha": sha,
        },
        "stage2_outcome_acceptance": {
            "decision": "ELEVATE_TO_GOLD_STAR", "owner": "Gerald Daquila",
            "timestamp": "2026-12-11T08:30:00Z", "accepted_application_sha": sha,
            "accepted_build_id": "render-build-123",
            "accepted_evidence_ref": "evidence://capture/1",
            "accepted_environment": "staging", "accepted_visitor_query": "test query",
            "accepted_visitor_route": "/api/query", "accepted_registry_source_sha": sha,
            "accepted_projection_sha": sha,
            "outcome_notes": "Owner reviewed visitor output and accepted.",
        },
    }


def test_valid_packet_passes_protocol_contract():
    assert validator.validate(valid_packet()) == []


def test_stage1_must_be_approved_before_bake():
    packet = valid_packet()
    packet["stage1_change_approval"]["decision"] = "REJECT"
    assert any("Stage 1 decision" in e for e in validator.validate(packet))


def test_bake_must_match_stage1_approved_sha():
    packet = valid_packet()
    packet["bake"]["application_sha"] = "b" * 40
    assert any("baked SHA must equal" in e for e in validator.validate(packet))


def test_stage2_requires_gerald_as_the_sole_final_adjudicator():
    packet = valid_packet()
    packet["stage2_outcome_acceptance"]["owner"] = "different-owner"
    assert any("Stage 2 owner must be Gerald Daquila" in e for e in validator.validate(packet))


def test_stage2_must_bind_exact_bake_and_evidence():
    packet = valid_packet()
    packet["stage2_outcome_acceptance"]["accepted_evidence_ref"] = "evidence://different"
    assert any("Stage 2 evidence must match bake" in e for e in validator.validate(packet))


def test_missing_owner_or_evidence_fails_closed():
    packet = valid_packet()
    packet["stage2_outcome_acceptance"]["owner"] = ""
    packet["bake"]["evidence_ref"] = ""
    errors = validator.validate(packet)
    assert any("Stage 2 owner required" in e for e in errors)
    assert any("bake.evidence_ref required" in e for e in errors)


def test_invalid_calendar_timestamp_fails_closed():
    packet = valid_packet()
    packet["stage1_change_approval"]["timestamp"] = "2026-99-44T08:00:00Z"
    assert any("valid ISO-8601" in e for e in validator.validate(packet))


def test_stage2_must_bind_baked_environment_query_route_and_registry_identity():
    packet = valid_packet()
    stage2 = packet["stage2_outcome_acceptance"]
    stage2["accepted_environment"] = "production"
    stage2["accepted_visitor_query"] = "different query"
    stage2["accepted_visitor_route"] = "/wrong-route"
    stage2["accepted_registry_source_sha"] = "b" * 40
    stage2["accepted_projection_sha"] = "c" * 40
    errors = validator.validate(packet)
    assert any("accepted_environment must match bake.environment" in e for e in errors)
    assert any("accepted_visitor_query must match bake.visitor_query" in e for e in errors)
    assert any("accepted_visitor_route must match bake.visitor_route" in e for e in errors)
    assert any("accepted_registry_source_sha must match bake.registry_source_sha" in e for e in errors)
    assert any("accepted_projection_sha must match bake.projection_sha" in e for e in errors)


def test_registry_and_projection_identity_are_required():
    packet = valid_packet()
    packet["bake"]["registry_source_sha"] = ""
    packet["bake"]["projection_sha"] = ""
    errors = validator.validate(packet)
    assert any("bake.registry_source_sha must be present" in e for e in errors)
    assert any("bake.projection_sha must be present" in e for e in errors)


def test_malformed_nested_sections_fail_closed_without_exception():
    for field in ("stage1_change_approval", "bake", "stage2_outcome_acceptance"):
        packet = valid_packet()
        packet[field] = ["not", "an", "object"]
        errors = validator.validate(packet)
        assert any(f"{field} must be object" in error for error in errors)


def test_non_object_packet_fails_closed_without_exception():
    assert validator.validate(["not", "a", "packet"]) == ["packet must be object"]


def test_stage2_accept_outcome_alone_is_not_gold_star_elevation_approval():
    packet = valid_packet()
    packet["stage2_outcome_acceptance"]["decision"] = "ACCEPT_OUTCOME"
    errors = validator.validate(packet)
    assert any("explicit ELEVATE_TO_GOLD_STAR" in error for error in errors)


def test_non_owner_cannot_authorize_gold_star_elevation():
    packet = valid_packet()
    packet["stage2_outcome_acceptance"]["owner"] = "someone else"
    errors = validator.validate(packet)
    assert any("Stage 2 owner must be Gerald Daquila" in error for error in errors)


def test_stage2_accept_outcome_alone_is_not_gold_star_elevation_approval():
    packet = valid_packet()
    packet["stage2_outcome_acceptance"]["decision"] = "ACCEPT_OUTCOME"
    errors = validator.validate(packet)
    assert any("explicit ELEVATE_TO_GOLD_STAR" in error for error in errors)


def test_non_owner_cannot_authorize_gold_star_elevation():
    packet = valid_packet()
    packet["stage2_outcome_acceptance"]["owner"] = "someone else"
    errors = validator.validate(packet)
    assert any("Stage 2 owner must be Gerald Daquila" in error for error in errors)
