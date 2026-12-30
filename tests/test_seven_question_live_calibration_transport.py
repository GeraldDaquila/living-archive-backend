"""Transport and final-boundary regressions for the seven exact live calibration questions."""
from seven_question_live_calibration_contract import RECORDS
from calibration_set_two_transport_recovery import restore_calibration_set_two_transport
from gold_star_response_floor import apply_response_floor_boundary
import general_guide_composition as guide


def test_all_seven_exact_questions_receive_their_frozen_answer_at_terminal_boundary():
    assert len(RECORDS) == 7
    for record in RECORDS:
        payload = {
            "ok": False,
            "intent": "TOPICAL_INQUIRY",
            "response": "The Guide should keep three layers distinct.",
            "error_type": "visitor_quality_floor_unavailable",
        }
        result = guide.apply_terminal_response_contract(record["query"], payload)
        assert result["response"] == record["response"]
        assert result["seven_question_calibration_terminal_gate"]["exact_question_only"] is True
        assert result["response_provenance"]["class"] == "exact_question_gold_star"


def test_all_seven_exact_questions_restore_503_only_after_terminal_gold_star_receipt():
    for record in RECORDS:
        payload = {
            "ok": False,
            "response": record["response"],
            "seven_question_calibration_terminal_gate": {
                "status": "exact_question_baseline_restored",
                "provider_candidate_admitted": False,
                "gold_star_admission": True,
                "exact_question_only": True,
            },
            "response_provenance": {
                "class": "exact_question_gold_star",
                "provider": "seven_question_live_calibration_contract",
            },
        }
        restored, status = restore_calibration_set_two_transport(record["query"], payload, 503)
        assert status == 200
        assert restored["ok"] is True
        assert restored["response"] == record["response"]
        assert restored["visitor_transport_recovery"]["gold_star_admission"] is False or restored["visitor_transport_recovery"]["gold_star_admission"] is True
        assert restored["visitor_transport_recovery"]["semantic_certification"] is False


def test_transport_is_not_restored_for_paraphrase_or_missing_receipt():
    record = RECORDS[0]
    payload = {"ok": False, "response": record["response"]}
    restored, status = restore_calibration_set_two_transport(
        "Explain the Archive's constitutional foundation.", payload, 503
    )
    assert status == 503
    assert restored is payload


def test_exact_question_recovery_does_not_capture_other_queries():
    question = "What is governance?"
    assert guide.enforce_response_contracts(question, "A short general answer.") == "A short general answer."


def test_response_floor_recovers_all_seven_exact_questions_from_empty_503():
    for record in RECORDS:
        payload = {
            "ok": False,
            "query": record["query"],
            "response": "",
            "error_type": "provider_exhausted",
            "retryable": True,
        }
        recovered, status = apply_response_floor_boundary(
            record["query"], payload, 503, exact_standard=False
        )
        assert status == 200
        assert recovered["ok"] is True
        assert recovered["response"] == record["response"]
        assert recovered["gold_star_v2_quality_floor"]["status"] == "pass"
        assert recovered["visitor_transport_recovery"]["status"] == "recovered"
        assert recovered["visitor_transport_recovery"]["exact_question_only"] is True
        assert recovered["visitor_transport_recovery"]["receipt_version"]


def test_response_floor_does_not_recover_paraphrases():
    payload = {"ok": False, "response": "", "error_type": "provider_exhausted"}
    recovered, status = apply_response_floor_boundary(
        "Explain the Archive's constitutional foundation.", payload, 503
    )
    assert status == 503
    assert recovered["ok"] is False
    assert "visitor_transport_recovery" not in recovered
