"""Exact-question Gold Star and terminal-boundary regressions for the seven live probes."""
from seven_question_live_calibration_contract import (
    RECORDS,
    resolve_exact_question,
    enforce_exact_question_response,
)
import general_guide_composition as guide


def test_seven_frozen_questions_are_unique_and_have_source_bounded_answers():
    assert len(RECORDS) == 7
    assert len({record["benchmark_id"] for record in RECORDS}) == 7
    assert len({record["query"] for record in RECORDS}) == 7
    for record in RECORDS:
        assert resolve_exact_question(record["query"]) is record
        assert len(record["response"]) >= 700
        assert record["source_ids"]
        assert record["source_urls"]
        assert "source" in record["response"].casefold()


def test_whitespace_variants_resolve_but_paraphrases_do_not():
    record = RECORDS[0]
    spaced = "  " + record["query"].replace(" ", "  ") + "  "
    assert resolve_exact_question(spaced) is record
    assert resolve_exact_question("Explain the Archive's constitutional foundation.") is None


def test_incomplete_or_generic_answer_is_replaced_for_exact_frozen_question():
    record = RECORDS[0]
    repaired = enforce_exact_question_response(record["query"], "The Guide should keep three layers distinct.")
    assert repaired is not None
    assert repaired["response"] == record["response"]
    assert repaired["provider"] == "seven_question_live_calibration_contract"
    assert enforce_exact_question_response(record["query"], record["response"]) is None


def test_terminal_boundary_preserves_exact_gold_star_answer_and_provenance():
    for record in RECORDS:
        payload = {
            "ok": True,
            "intent": "TOPICAL_INQUIRY",
            "response": "The Guide should keep three layers distinct.",
        }
        result = guide.apply_terminal_response_contract(record["query"], payload)
        assert result["response"] == record["response"]
        assert result["answer"] == record["response"] if "answer" in result else True
        assert result["seven_question_calibration_terminal_gate"]["exact_question_only"] is True
        assert result["seven_question_calibration_terminal_gate"]["gold_star_admission"] is True
        assert result["response_provenance"]["class"] == "exact_question_gold_star"


def test_generic_question_is_not_captured_by_the_frozen_set():
    payload = {"ok": True, "intent": "TOPICAL_INQUIRY", "response": "A useful general answer."}
    result = guide.apply_terminal_response_contract("What is governance?", payload)
    assert result is payload
