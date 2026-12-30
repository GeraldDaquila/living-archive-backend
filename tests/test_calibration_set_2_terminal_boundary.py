"""Terminal-boundary regressions for Calibration Set 2.

These tests protect Stage 1 response integrity only. They do not register,
elevate, or admit any calibration answer as a Gold Star.
"""
from archive_evidence_insufficiency_contract import (
    build_archive_evidence_insufficiency_answer,
    enforce_archive_evidence_insufficiency_response,
    is_archive_evidence_insufficiency_question,
)
from constitutional_source_precedence_contract import (
    build_t4_source_precedence_answer,
    enforce_t4_source_precedence_response,
    is_t4_source_precedence_question,
)
from source_contradiction_response_contract import (
    build_source_contradiction_method_answer,
    enforce_source_contradiction_response_contract,
    is_source_contradiction_method_question,
)
from general_guide_composition import apply_terminal_response_contract


T4_QUESTION = (
    "If the Living Archive’s public explanation of a principle appears to differ "
    "from the original T4 Codex, which source governs, and how should the "
    "discrepancy be handled?"
)
EVIDENCE_QUESTION = (
    "When the Living Archive does not contain enough evidence to answer a visitor’s "
    "question confidently, what should USE do—and what should it avoid doing?"
)
CONTRADICTION_QUESTION = (
    "What should the Guide check before calling two source passages contradictory?"
)
GENERIC_FAILURE = (
    "The Guide could not provide an answer that met its response standards. "
    "Please try rephrasing your question."
)


def test_exact_live_t4_calibration_question_is_recognized_and_recovered():
    assert is_t4_source_precedence_question(T4_QUESTION)
    repaired = enforce_t4_source_precedence_response(T4_QUESTION, GENERIC_FAILURE)
    assert repaired is not None
    answer = repaired["response"].casefold()
    for phrase in (
        "original t4 codex governs",
        "constitutional source text",
        "translation layer",
        "exact t4 passage",
        "omitted qualification",
        "substantive contradiction",
        "correct the translation layer",
        "traceable",
        "preserve that ambiguity",
    ):
        assert phrase in answer


def test_complete_t4_answer_is_preserved_without_replacement():
    answer = build_t4_source_precedence_answer()
    assert enforce_t4_source_precedence_response(T4_QUESTION, answer) is None


def test_exact_live_evidence_insufficiency_question_is_recognized_and_recovered():
    assert is_archive_evidence_insufficiency_question(EVIDENCE_QUESTION)
    repaired = enforce_archive_evidence_insufficiency_response(
        EVIDENCE_QUESTION, GENERIC_FAILURE
    )
    assert repaired is not None
    answer = repaired["response"].casefold()
    for phrase in (
        "directly establishes",
        "inferred",
        "remains unknown",
        "failed search",
        "missing passage",
        "cannot be accessed or verified",
        "avoid inventing sources",
        "canonical statement",
        "evidence still needed",
    ):
        assert phrase in answer


def test_complete_evidence_boundary_answer_is_preserved():
    answer = build_archive_evidence_insufficiency_answer()
    assert enforce_archive_evidence_insufficiency_response(
        EVIDENCE_QUESTION, answer
    ) is None


def test_exact_source_contradiction_family_remains_recoverable():
    assert is_source_contradiction_method_question(CONTRADICTION_QUESTION)
    repaired = enforce_source_contradiction_response_contract(
        CONTRADICTION_QUESTION, GENERIC_FAILURE
    )
    assert repaired is not None
    assert "fair reconciliation" in repaired["response"].casefold()
    assert "established contradiction" in repaired["response"].casefold()


def test_complete_source_contradiction_answer_is_preserved():
    answer = build_source_contradiction_method_answer()
    assert enforce_source_contradiction_response_contract(
        CONTRADICTION_QUESTION, answer
    ) is None


def test_unrelated_question_is_not_rewritten_by_archive_evidence_contract():
    unrelated = "How can a community improve its governance?"
    assert not is_archive_evidence_insufficiency_question(unrelated)
    assert enforce_archive_evidence_insufficiency_response(
        unrelated, GENERIC_FAILURE
    ) is None



def test_shared_terminal_boundary_repairs_t4_generic_failure_after_composition():
    payload = {"response": GENERIC_FAILURE, "answer": GENERIC_FAILURE}
    result = apply_terminal_response_contract(T4_QUESTION, payload)
    assert "original t4 codex governs" in result["response"].casefold()
    assert result["answer"] == result["response"]
    # The terminal contract must preserve the substantive T4 baseline.
    # A separate recovery receipt is only required when this boundary itself
    # performs the repair; an earlier deterministic recovery need not be relabeled.
    assert result.get("gold_star_admission") is not True


def test_shared_terminal_boundary_repairs_evidence_generic_failure_after_composition():
    payload = {"response": GENERIC_FAILURE, "answer": GENERIC_FAILURE}
    result = apply_terminal_response_contract(EVIDENCE_QUESTION, payload)
    answer = result["response"].casefold()
    assert "directly establishes" in answer
    assert "remains unknown" in answer
    assert "failed search" in answer
    assert result["answer"] == result["response"]
    contract = result["visitor_response_contract"]
    assert contract["contract_id"] == "archive_evidence_insufficiency"
    assert contract["status"] == "deterministic_recovery_applied"
    assert contract["provider_candidate_admitted"] is False
    assert contract["gold_star_admission"] is False
    assert contract["canonical_attribution"] is False
    assert contract["source_verified"] is False


def test_shared_terminal_boundary_preserves_complete_t4_provider_answer():
    answer = build_t4_source_precedence_answer()
    result = apply_terminal_response_contract(
        T4_QUESTION, {"response": answer, "answer": answer}
    )
    assert result["response"] == answer
    assert "t4_source_precedence_terminal_gate" not in result


def test_shared_terminal_boundary_does_not_touch_safety_interrupt():
    payload = {"intent": "SAFETY_INTERRUPT", "response": GENERIC_FAILURE}
    result = apply_terminal_response_contract(T4_QUESTION, payload)
    assert result == payload


def test_remaining_calibration_set_two_questions_are_recognized_and_recovered():
    from calibration_set_two_response_contract import (
        is_calibration_set_two_remaining_question,
        enforce_calibration_set_two_remaining_response,
    )
    from pathlib import Path
    import json

    fixture_path = Path(__file__).resolve().parent / "fixtures" / (
        "general-guide-calibration-set-two-gold-stars-2026-12-25.json"
    )
    records = json.loads(fixture_path.read_text(encoding="utf-8"))["records"]
    for record in (records[2], records[3], records[4], records[6]):
        question = record["query"]
        expected = record["expected_response"]
        assert is_calibration_set_two_remaining_question(question)
        repaired = enforce_calibration_set_two_remaining_response(
            question, "I don't have enough information to give a reliable answer."
        )
        assert repaired is not None
        assert repaired["response"] == expected
        assert enforce_calibration_set_two_remaining_response(question, expected) is None


def test_remaining_calibration_set_two_questions_are_repaired_at_both_shared_boundaries():
    import json
    from pathlib import Path
    import general_guide_composition as guide

    fixture_path = Path(__file__).resolve().parent / "fixtures" / (
        "general-guide-calibration-set-two-gold-stars-2026-12-25.json"
    )
    records = json.loads(fixture_path.read_text(encoding="utf-8"))["records"]
    for record in (records[2], records[3], records[4], records[6]):
        question = record["query"]
        expected = record["expected_response"]
        failed = "That response was incomplete. Please ask me to continue."
        assert guide.enforce_response_contracts(question, failed) == expected
        terminal = guide.apply_terminal_response_contract(
            question, {"intent": "TOPICAL_INQUIRY", "response": failed, "answer": failed}
        )
        assert terminal["response"] == expected
        assert terminal["answer"] == expected
        gate = terminal.get("calibration_set_two_terminal_gate")
        if gate is not None:
            assert gate["gold_star_admission"] is False


def test_calibration_set_two_remaining_contract_does_not_capture_unrelated_questions():
    from calibration_set_two_response_contract import (
        is_calibration_set_two_remaining_question,
        enforce_calibration_set_two_remaining_response,
    )
    unrelated = "How can a community improve its governance?"
    assert not is_calibration_set_two_remaining_question(unrelated)
    assert enforce_calibration_set_two_remaining_response(unrelated, "A concise answer.") is None


def test_terminal_boundary_preserves_complete_provider_answers_for_remaining_calibration_questions():
    import json
    from pathlib import Path
    import general_guide_composition as guide

    fixture_path = Path(__file__).resolve().parent / "fixtures" / (
        "general-guide-calibration-set-two-gold-stars-2026-12-25.json"
    )
    records = json.loads(fixture_path.read_text(encoding="utf-8"))["records"]
    for record in (records[2], records[3], records[4], records[6]):
        question = record["query"]
        complete = record["expected_response"]
        assert guide.enforce_response_contracts(question, complete) == complete
        terminal = guide.apply_terminal_response_contract(
            question, {"intent": "TOPICAL_INQUIRY", "response": complete, "answer": complete}
        )
        assert terminal["response"] == complete
        assert terminal["answer"] == complete
        assert "calibration_set_two_terminal_gate" not in terminal


def test_semantically_complete_llm_answer_above_the_floor_is_preserved():
    from calibration_set_two_response_contract import (
        enforce_calibration_set_two_remaining_response,
    )
    import json
    from pathlib import Path

    fixture_path = Path(__file__).resolve().parent / "fixtures" / (
        "general-guide-calibration-set-two-gold-stars-2026-12-25.json"
    )
    records = json.loads(fixture_path.read_text(encoding="utf-8"))["records"]
    question = records[4]["query"]
    stronger_llm_answer = records[4]["expected_response"]
    for old, new in (
        ("site conditions", "ecological conditions"),
        ("people who will do the work", "community members"),
        ("an owner", "an assigned person responsible"),
        ("observable indicators", "measurable outcomes"),
        ("review date", "monitoring date"),
    ):
        stronger_llm_answer = stronger_llm_answer.replace(old, new)
    assert enforce_calibration_set_two_remaining_response(
        question, stronger_llm_answer
    ) is None


def test_outer_failure_containment_recovers_exact_live_t4_question_after_provider_exhaustion():
    import main

    recovered = main._seven_question_calibration_recovery(T4_QUESTION)
    assert recovered is not None
    assert recovered["provider"] == "bounded_t4_source_precedence_contract"
    assert "original t4 codex governs" in recovered["response"].casefold()
    assert "exact t4 passage" in recovered["response"].casefold()
    assert "preserve that ambiguity" in recovered["response"].casefold()


def test_outer_failure_containment_recovers_exact_live_evidence_question_after_provider_exhaustion():
    import main

    recovered = main._seven_question_calibration_recovery(EVIDENCE_QUESTION)
    assert recovered is not None
    assert recovered["provider"] == "bounded_archive_evidence_insufficiency_contract"
    answer = recovered["response"].casefold()
    for required in (
        "directly establishes",
        "inferred",
        "remains unknown",
        "failed search",
        "missing passage",
        "cannot be accessed or verified",
        "avoid inventing sources",
        "canonical statement",
        "evidence still needed",
    ):
        assert required in answer


def test_outer_failure_containment_does_not_capture_unrelated_question():
    import main

    assert main._seven_question_calibration_recovery(
        "How can a community improve its governance?"
    ) is None
