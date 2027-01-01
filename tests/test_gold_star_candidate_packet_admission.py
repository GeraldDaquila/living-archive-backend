"""Tests for registry-diff owner approval packet admission."""
import importlib.util
import json
from pathlib import Path

MODULE = Path(__file__).parents[1] / "scripts" / "check_gold_star_candidate_packets.py"
spec = importlib.util.spec_from_file_location("candidate_packets", MODULE)
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)

APPROVED = "USER_APPROVED_GOLD_STANDARD"

def reg(*records):
    return {"records": list(records)}

def record(key, status, **extra):
    return {"benchmark_id": key, "status": status, **extra}

def approved_nonruntime(key="candidate"):
    return record(
        key, APPROVED,
        runtime_transfer=False,
        explicit_user_elevation_approval=True,
        user_reviewed_response=True,
        user_approved_at="2027-01-01",
        elevation_approval_evidence="Explicit owner approval recorded in issue #3079.",
        approval_state="USER APPROVED GOLD STAR — runtime transfer withheld pending exact response freeze",
        gold_star_capabilities={
            "exact_answer_authority": False,
            "active_quality_contributor": False,
            "deterministic_fallback_eligible": False,
            "structural_learning_authority": False,
            "quality_floor_authority": False,
            "bounded_same_theme_family_transfer": False,
        },
    )

def test_newly_approved_nonruntime_record_uses_recorded_owner_decision_without_second_approval(tmp_path):
    base = reg()
    head = reg(approved_nonruntime())
    assert checker.candidates(base, head) == ["candidate"]
    assert checker.check(base, head, tmp_path) == ["candidate"]

def test_runtime_capable_newly_approved_record_requires_packet(tmp_path):
    base = reg()
    head = reg(record("new", APPROVED, runtime_transfer=True))
    try:
        checker.check(base, head, tmp_path)
    except ValueError as exc:
        assert "runtime-capable" in str(exc)
    else:
        raise AssertionError("runtime-capable approval without artifact-bound packet must fail closed")

def test_incomplete_nonruntime_owner_evidence_requires_packet(tmp_path):
    base = reg()
    head = reg(record("new", APPROVED, runtime_transfer=False, explicit_user_elevation_approval=True))
    try:
        checker.check(base, head, tmp_path)
    except ValueError as exc:
        assert "runtime-capable" in str(exc)
    else:
        raise AssertionError("incomplete owner evidence must not be accepted")

def test_existing_approved_records_are_not_retroactively_gated(tmp_path):
    base = reg(record("old", APPROVED))
    head = reg(record("old", APPROVED))
    assert checker.check(base, head, tmp_path) == []

def test_nonapproved_to_nonapproved_is_not_candidate():
    base = reg(record("new", "PENDING"))
    head = reg(record("new", "REVIEW"))
    assert checker.candidates(base, head) == []

def test_status_transition_to_approved_requires_evidence_or_packet(tmp_path):
    base = reg(record("new", "PENDING"))
    head = reg(record("new", APPROVED))
    try:
        checker.check(base, head, tmp_path)
    except ValueError as exc:
        assert "requires" in str(exc)
    else:
        raise AssertionError("approval transition without evidence or packet must fail")

def test_mismatched_packet_change_id_fails(tmp_path):
    base = reg()
    head = reg(record("candidate", APPROVED, runtime_transfer=True))
    (tmp_path / "candidate.json").write_text(json.dumps({"change_id":"other"}), encoding="utf-8")
    try:
        checker.check(base, head, tmp_path)
    except ValueError as exc:
        assert "change_id" in str(exc)
    else:
        raise AssertionError("packet ID mismatch must fail")

def test_duplicate_benchmark_id_rejected():
    try:
        checker.record_map(reg(record("dup", APPROVED), record("dup", "PENDING")))
    except ValueError as exc:
        assert "duplicate" in str(exc)
    else:
        raise AssertionError("duplicate registry IDs must fail closed")

def test_packet_bake_query_must_match_registry_candidate(tmp_path):
    base = reg()
    head = reg(record("candidate", APPROVED, runtime_transfer=True, query="Registry-approved visitor query"))
    packet = {"change_id":"candidate", "bake":{"visitor_query":"different query"}}
    (tmp_path / "candidate.json").write_text(json.dumps(packet), encoding="utf-8")
    try:
        checker.check(base, head, tmp_path)
    except ValueError as exc:
        assert "visitor_query" in str(exc)
    else:
        raise AssertionError("packet query mismatch must fail closed")

def test_non_object_packet_fails_closed(tmp_path):
    base = reg()
    head = reg(record("candidate", APPROVED, runtime_transfer=True))
    (tmp_path / "candidate.json").write_text(json.dumps(["not", "an", "object"]), encoding="utf-8")
    try:
        checker.check(base, head, tmp_path)
    except ValueError as exc:
        assert "must be a JSON object" in str(exc)
    else:
        raise AssertionError("non-object approval packet must fail closed")

def test_non_object_bake_section_fails_closed(tmp_path):
    base = reg()
    head = reg(record("candidate", APPROVED, runtime_transfer=True))
    (tmp_path / "candidate.json").write_text(json.dumps({"change_id":"candidate", "bake":["invalid"]}), encoding="utf-8")
    try:
        checker.check(base, head, tmp_path)
    except ValueError as exc:
        assert "bake section" in str(exc)
    else:
        raise AssertionError("non-object bake section must fail closed")
