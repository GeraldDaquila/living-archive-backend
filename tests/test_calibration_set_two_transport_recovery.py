"""End-to-end transport-state regressions for Calibration Set 2 terminal recovery."""
import json
from pathlib import Path

import general_guide_composition as guide
from calibration_set_two_transport_recovery import (
    restore_calibration_set_two_transport,
)


GENERIC_FAILURE = (
    "The Guide could not provide an answer that met its response standards. "
    "Please try rephrasing your question."
)
FIXTURE = Path(__file__).resolve().parent / "fixtures" / (
    "general-guide-calibration-set-two-gold-stars-2026-12-25.json"
)


def test_all_seven_terminal_repairs_restore_transport_success_after_503():
    records = json.loads(FIXTURE.read_text(encoding="utf-8"))["records"]
    assert len(records) == 7

    for record in records:
        question = record["query"]
        payload = {
            "ok": False,
            "response": GENERIC_FAILURE,
            "answer": GENERIC_FAILURE,
            "error_type": "visitor_quality_floor_unavailable",
            "failure_kind": "application_contract",
            "retryable": True,
            "message": "No deterministic answer floor was available.",
        }
        repaired = guide.apply_terminal_response_contract(question, payload)
        restored, status = restore_calibration_set_two_transport(
            question, repaired, 503
        )

        assert status == 200, record["benchmark_id"]
        assert restored["ok"] is True, record["benchmark_id"]
        assert restored["response"] == restored["answer"], record["benchmark_id"]
        assert len(restored["response"]) >= 450, record["benchmark_id"]
        assert "error_type" not in restored
        assert "failure_kind" not in restored
        assert restored["retryable"] is False
        receipt = restored["visitor_transport_recovery"]
        assert receipt["status"] == "recovered"
        assert receipt["http_status_restored"] is True
        assert receipt["gold_star_admission"] is False
        assert receipt["semantic_certification"] is False
        assert receipt["canonical_attribution"] is False


def test_transport_status_is_not_restored_without_a_terminal_repair_receipt():
    payload = {
        "ok": False,
        "response": GENERIC_FAILURE,
        "error_type": "visitor_quality_floor_unavailable",
    }
    restored, status = restore_calibration_set_two_transport(
        "An unrelated question?", payload, 503
    )
    assert status == 503
    assert restored is payload


def test_transport_status_is_not_restored_for_incomplete_terminal_text():
    question = json.loads(FIXTURE.read_text(encoding="utf-8"))["records"][0]["query"]
    payload = {
        "ok": False,
        "response": "The original T4 Codex governs.",
        "t4_source_precedence_terminal_gate": {
            "status": "deterministic_baseline_restored",
            "provider_candidate_admitted": False,
            "gold_star_admission": False,
        },
    }
    restored, status = restore_calibration_set_two_transport(
        question, payload, 503
    )
    assert status == 503
    assert restored is payload


def test_transport_restores_shared_response_floor_provenance_alias():
    from calibration_set_two_response_contract import (
        build_calibration_set_two_remaining_answer,
        is_calibration_set_two_remaining_question,
    )

    records = json.loads(FIXTURE.read_text(encoding="utf-8"))["records"]
    matched = [
        record["query"] for record in records
        if is_calibration_set_two_remaining_question(record["query"])
    ]
    assert matched

    for question in matched:
        response = build_calibration_set_two_remaining_answer(question)
        payload = {
            "ok": False,
            "response": response,
            "response_provenance": {
                "class": "deterministic_recovery",
                "provider": "calibration_set_two_response_contract",
                "model": "bounded-calibration-set-two-recovery-v1",
                "llm_candidate_admitted": False,
            },
        }
        restored, status = restore_calibration_set_two_transport(
            question, payload, 503
        )
        assert status == 200
        assert restored["ok"] is True
        assert restored["response"] == response
        receipt = restored["visitor_transport_recovery"]
        assert receipt["gold_star_admission"] is False
        assert receipt["question_family_gate"] == "calibration_set_two_terminal_gate"
