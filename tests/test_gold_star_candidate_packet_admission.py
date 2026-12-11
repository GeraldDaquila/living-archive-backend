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

def record(key, status):
    return {"benchmark_id": key, "status": status}

def test_newly_approved_record_requires_packet(tmp_path):
    base = reg(record("old", APPROVED))
    head = reg(record("old", APPROVED), record("new", APPROVED))
    assert checker.candidates(base, head) == ["new"]
    try:
        checker.check(base, head, tmp_path)
    except ValueError as exc:
        assert "requires" in str(exc)
    else:
        raise AssertionError("new approval without packet must fail closed")

def test_existing_approved_records_are_not_retroactively_gated(tmp_path):
    base = reg(record("old", APPROVED))
    head = reg(record("old", APPROVED))
    assert checker.check(base, head, tmp_path) == []

def test_nonapproved_to_nonapproved_is_not_candidate():
    base = reg(record("new", "PENDING"))
    head = reg(record("new", "REVIEW"))
    assert checker.candidates(base, head) == []

def test_status_transition_to_approved_requires_packet(tmp_path):
    base = reg(record("new", "PENDING"))
    head = reg(record("new", APPROVED))
    assert checker.candidates(base, head) == ["new"]
    try:
        checker.check(base, head, tmp_path)
    except ValueError as exc:
        assert "requires" in str(exc)
    else:
        raise AssertionError("approval transition without packet must fail")

def test_mismatched_packet_change_id_fails(tmp_path):
    base = reg()
    head = reg(record("candidate", APPROVED))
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
    head = reg({"benchmark_id":"candidate", "status":APPROVED, "query":"Registry-approved visitor query"})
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
    head = reg(record("candidate", APPROVED))
    (tmp_path / "candidate.json").write_text(json.dumps(["not", "an", "object"]), encoding="utf-8")
    try:
        checker.check(base, head, tmp_path)
    except ValueError as exc:
        assert "must be a JSON object" in str(exc)
    else:
        raise AssertionError("non-object approval packet must fail closed")


def test_non_object_bake_section_fails_closed(tmp_path):
    base = reg()
    head = reg(record("candidate", APPROVED))
    (tmp_path / "candidate.json").write_text(json.dumps({"change_id":"candidate", "bake":["invalid"]}), encoding="utf-8")
    try:
        checker.check(base, head, tmp_path)
    except ValueError as exc:
        assert "bake section" in str(exc)
    else:
        raise AssertionError("non-object bake section must fail closed")
