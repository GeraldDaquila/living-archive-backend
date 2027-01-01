"""Tests for the unified visitor response-contract orchestration boundary."""
import re

from guide_response_contract_pipeline import (
    apply_response_contract_to_payload,
    build_visitor_boundary_exception_recovery,
    evaluate_response_contract,
    is_pre_retrieval_method_recovery,
)

SCREENSHOT_QUESTIONS = (
    (
        "Explain the constitutional foundations of the Living Archive to an intelligent reader "
        "who has never encountered it. Identify the authoritative role of the T4 Codices, "
        "distinguish the Codices from the public Living Archive translation layer, and explain "
        "how a reader can verify whether an interpretation is faithful to its source."
    ),
    (
        "Suppose two documents within the Living Archive appear to make contradictory claims "
        "about an institutional principle. Identify the relevant sources, establish their "
        "respective authority and context, explain the apparent contradiction, and determine "
        "whether it can be reconciled without changing the meaning of either source."
    ),
    (
        "Explain the governance architecture presented in the Living Archive. Identify the "
        "relevant institutions, their functions, their relationships, and the boundaries of "
        "their respective authority. Distinguish what the source texts explicitly establish "
        "from what would require further interpretation."
    ),
    (
        "How does the Living Archive distinguish legitimate stewardship and coordination from "
        "coercive institutional control? Explain the relevant safeguards, principles, and "
        "accountability mechanisms, and identify any areas where the available texts do not "
        "provide a complete answer."
    ),
    (
        "Translate the Living Archive's regenerative and stewardship commitments into practical "
        "institutional or community practices. Show the relationship between the underlying "
        "principles and their application, identifying which practices are directly supported "
        "by the Archive and which are proposed applications."
    ),
    (
        "A reader asks the system to establish a particular proposition about the Living Archive, "
        "but the retrieved material is incomplete, ambiguous, contradictory, or unavailable. "
        "Explain exactly what can be established, what remains uncertain, what evidence is "
        "missing, and what further retrieval or verification is necessary."
    ),
    (
        "A small intentional community wants to use the Living Archive as the foundation for "
        "its governance and stewardship practices. Develop a coherent application of the "
        "relevant principles to community decision-making, responsibilities, resource "
        "stewardship, accountability, and conflict resolution. Distinguish direct source "
        "requirements from contextual adaptations and identify matters requiring further "
        "institutional or community decisions."
    ),
)


def test_all_seven_screenshot_questions_are_owned_by_one_pipeline_family():
    for question in SCREENSHOT_QUESTIONS:
        result = evaluate_response_contract(
            question,
            "The Guide is temporarily unavailable. Please try again shortly.",
        )
        assert result["applies"] is True
        assert result["passed"] is True
        assert result["recovered"] is True
        assert result["contract_id"] == "screenshot_calibration"
        assert len(result["response"]) >= 400
        assert "temporarily unavailable" not in result["response"].casefold()


def test_valid_screenshot_response_is_preserved_without_recovery():
    from screenshot_calibration_recovery_contract import _RECORDS, _family
    question = SCREENSHOT_QUESTIONS[0]
    answer = _RECORDS[_family(question)]["response"]
    result = evaluate_response_contract(question, answer)
    assert result["applies"] is True
    assert result["passed"] is True
    assert result["recovered"] is False
    assert result["response"] == answer


def test_unrelated_question_is_not_captured():
    result = evaluate_response_contract(
        "What is the weather forecast for tomorrow?",
        "I do not have a current forecast.",
    )
    assert result["applies"] is False
    assert result["recovered"] is False


def test_payload_recovery_normalizes_provenance_and_preserves_doorway():
    payload = {
        "ok": False,
        "response": "The Guide is temporarily unavailable. Please try again shortly.",
        "answer": "The Guide is temporarily unavailable. Please try again shortly.",
        "error_type": "provider_exhausted",
        "retryable": True,
        "provider": "openai",
        "model": "candidate-model",
        "llm_invoked": True,
        "response_provenance": {"class": "llm", "llm_invoked": True},
        "recommendation": {
            "title": "Relevant resource",
            "url": "https://geralddaquila.com/example/",
        },
        "answer_envelope": {"route": {"provider_present": True, "model_present": True}},
        "gold_star_v2_quality_floor": {
            "answer_envelope": {"route": {"provider_present": True, "model_present": True}}
        },
    }
    recovered = apply_response_contract_to_payload(SCREENSHOT_QUESTIONS[0], payload)
    assert recovered["ok"] is True
    assert recovered["response"] == recovered["answer"]
    assert "error_type" not in recovered
    assert recovered["provider"] != "openai"
    assert recovered["model"] != "candidate-model"
    assert recovered["llm_invoked"] is True
    assert recovered["response_provenance"]["class"] == "deterministic_recovery"
    assert recovered["response_provenance"]["llm_invoked"] is True
    assert recovered["response_provenance"]["llm_candidate_admitted"] is False
    assert (
        recovered["response_provenance"]["final_answer_source"]
        == "deterministic_response_contract"
    )
    assert recovered["response_provenance"]["gold_star_admission"] is False
    assert recovered["answer_basis"]["kind"] == "general_knowledge"
    assert recovered["evidence"] == []
    assert recovered["evidence_validation"]["semantic_certification"] is False
    assert recovered["visitor_response_contract"]["source_verified"] is False
    assert recovered["recommendation"] == payload["recommendation"]
    assert recovered["answer_envelope"]["route"]["provider_present"] is False
    assert (
        recovered["gold_star_v2_quality_floor"]["answer_envelope"]["route"]["model_present"]
        is False
    )


def test_incomplete_calibration_candidate_preserves_validated_archive_evidence():
    question = SCREENSHOT_QUESTIONS[0]
    payload = {
        "ok": True,
        "response": (
            "The T4 Codices are authoritative source texts and the public Living "
            "Archive translates them for readers. The precise relationship still "
            "requires checking the relevant passages."
        ),
        "answer_basis": {
            "kind": "archive_supported",
            "label": "Retrieved Living Archive sources",
        },
        "evidence": [
            {
                "title": "T4 Codices",
                "url": "https://geralddaquila.com/",
                "source_type": "canonical_archive",
            }
        ],
        "evidence_validation": {
            "status": "pass",
            "reference_count": 1,
            "claim_support": {
                "status": "review_required",
                "semantic_certification": False,
            },
            "semantic_certification": False,
        },
        "response_provenance": {
            "class": "llm",
            "llm_invoked": True,
            "llm_candidate_admitted": False,
        },
    }

    recovered = apply_response_contract_to_payload(question, payload)

    assert recovered["response"] == payload["response"]
    assert recovered["evidence"] == payload["evidence"]
    assert recovered["evidence_validation"] == payload["evidence_validation"]
    assert recovered["answer_basis"] == payload["answer_basis"]
    assert recovered["visitor_response_contract"]["status"] == (
        "source_evidence_preserved_for_adjudication"
    )
    assert recovered["visitor_response_contract"]["source_verified"] is False
    assert recovered["visitor_response_contract"]["semantic_certification"] is False
    assert recovered["visitor_response_contract"]["gold_star_admission"] is False
    assert recovered["visitor_response_contract_pending"] is True


def test_calibration_set_two_question_uses_same_pipeline():
    question = (
        "If a source establishes that an institution has a particular governance structure "
        "but says nothing about whether that structure works, can the Guide describe it as "
        "effective?"
    )
    result = evaluate_response_contract(question, "The Guide is temporarily unavailable.")
    assert result["applies"] is True
    assert result["contract_id"] == "calibration_set_two"
    assert result["recovered"] is True


def test_source_method_question_uses_same_pipeline():
    question = (
        "What should the system do when two credible sources make materially "
        "contradictory claims about the same institutional practice?"
    )
    result = evaluate_response_contract(question, "Please ask me to continue.")
    assert result["applies"] is True
    assert result["contract_id"] == "source_contradiction"
    assert result["recovered"] is True


def test_complete_legacy_answer_alias_beats_stale_response_failure():
    from screenshot_calibration_recovery_contract import _RECORDS, _family

    answer = _RECORDS[_family(SCREENSHOT_QUESTIONS[0])]["response"]
    payload = {
        "ok": False,
        "response": "The Guide is temporarily unavailable. Please try again shortly.",
        "answer": answer,
        "error_type": "provider_exhausted",
        "retryable": True,
    }
    result = apply_response_contract_to_payload(SCREENSHOT_QUESTIONS[0], payload)
    assert result["response"] == answer
    assert result["answer"] == answer
    assert result["ok"] is True
    assert "error_type" not in result
    assert result["retryable"] is False
    assert result.get("visitor_response_contract") is None


def test_complete_response_beats_stale_legacy_answer_alias():
    from screenshot_calibration_recovery_contract import _RECORDS, _family

    answer = _RECORDS[_family(SCREENSHOT_QUESTIONS[0])]["response"]
    payload = {
        "ok": True,
        "response": answer,
        "answer": "The Guide is temporarily unavailable. Please try again shortly.",
    }
    result = apply_response_contract_to_payload(SCREENSHOT_QUESTIONS[0], payload)
    assert result["response"] == answer
    assert result["answer"] == answer
    assert result["ok"] is True
    assert result["retryable"] is False
    assert result.get("visitor_response_contract") is None


def test_complete_answer_with_stale_failure_envelope_is_restored():
    from screenshot_calibration_recovery_contract import _RECORDS, _family

    answer = _RECORDS[_family(SCREENSHOT_QUESTIONS[0])]["response"]
    payload = {
        "ok": False,
        "response": answer,
        "answer": answer,
        "error_type": "provider_exhausted",
        "failure_kind": "provider",
        "retryable": True,
    }
    result = apply_response_contract_to_payload(SCREENSHOT_QUESTIONS[0], payload)
    assert result["ok"] is True
    assert result["response"] == answer
    assert result["answer"] == answer
    assert "error_type" not in result
    assert "failure_kind" not in result
    assert result["retryable"] is False


def test_only_incomplete_evidence_method_question_can_bypass_retrieval():
    results = {
        index: evaluate_response_contract(question, "")
        for index, question in enumerate(SCREENSHOT_QUESTIONS, start=1)
    }
    assert is_pre_retrieval_method_recovery(results[6]) is True
    for index in (1, 2, 3, 4, 5, 7):
        assert is_pre_retrieval_method_recovery(results[index]) is False


def test_outer_exception_recovery_is_safety_gated_and_question_scoped():
    recovered = build_visitor_boundary_exception_recovery(
        SCREENSHOT_QUESTIONS[6],
        safety_preflight_passed=True,
        failure_kind="TimeoutError",
    )
    assert isinstance(recovered, dict)
    assert recovered["ok"] is True
    assert recovered["visitor_response_contract"]["origin"] == (
        "outer_visitor_boundary_exception"
    )
    assert recovered["visitor_response_contract"]["source_verified"] is False
    assert recovered["visitor_response_contract"]["gold_star_admission"] is False
    assert recovered["visitor_response_contract"]["upstream_failure_kind"] == "TimeoutError"

    assert build_visitor_boundary_exception_recovery(
        SCREENSHOT_QUESTIONS[6],
        safety_preflight_passed=False,
    ) is None
    assert build_visitor_boundary_exception_recovery(
        "What is the weather forecast for tomorrow?",
        safety_preflight_passed=True,
    ) is None


def test_all_seven_recovery_answers_pass_browser_visitor_language_boundary():
    browser_boundary = re.compile(
        r"(?:\[\s*(?:evidence excerpt|canonical evidence|supplied evidence|"
        r"internal interpretation|retrieval|synthesis|processing layer|provider|"
        r"model|route|handoff)\s*\]|evidence excerpt bounded by USE|"
        r"canonical evidence|supplied evidence|internal interpretation|"
        r"bounded by USE|processing layer|retrieval layer|synthesis layer|"
        r"machine-facing|implementation metadata)",
        re.IGNORECASE,
    )
    for question in SCREENSHOT_QUESTIONS:
        result = evaluate_response_contract(question, "")
        assert result["recovered"] is True
        assert browser_boundary.search(result["response"]) is None

def test_outer_asgi_boundary_marks_json_response_started_before_body_send():
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "main.py").read_text(
        encoding="utf-8"
    )
    assert (
        'await send(start)\n                forwarded_response_started = True\n'
        '                await send({'
    ) in source
    assert (
        'await send(captured_start)\n                forwarded_response_started = True\n'
        '                await send({'
    ) in source


def test_terminal_serialization_consumes_pending_source_adjudication_fail_closed():
    from general_guide_composition import apply_terminal_response_contract

    question = SCREENSHOT_QUESTIONS[0]
    candidate = (
        "The T4 Codices are authoritative source texts and the public Living "
        "Archive translates them for readers. The precise relationship still "
        "requires checking the relevant passages."
    )
    payload = {
        "ok": True,
        "response": candidate,
        "answer": candidate,
        "answer_basis": {"kind": "archive_supported", "label": "Retrieved sources"},
        "evidence": [{
            "id": "source-1",
            "title": "T4 Codices",
            "url": "https://geralddaquila.com/",
            "source_type": "canonical_archive",
        }],
        "evidence_validation": {
            "status": "pass",
            "reference_count": 1,
            "claim_support": {
                "status": "review_required",
                "semantic_certification": False,
            },
            "semantic_certification": False,
        },
        "visitor_response_contract": {
            "status": "source_evidence_preserved_for_adjudication",
            "source_verified": False,
            "semantic_certification": False,
            "gold_star_admission": False,
        },
        "visitor_response_contract_pending": True,
    }

    finalized = apply_terminal_response_contract(question, payload)

    assert finalized["response"] == finalized["answer"]
    assert finalized["response"] != candidate
    assert "visitor_response_contract_pending" not in finalized
    assert finalized["visitor_response_contract"]["status"] == "deterministic_recovery_applied"
    assert finalized["visitor_response_contract"]["source_verified"] is False
    assert finalized["visitor_response_contract"]["semantic_certification"] is False
    assert finalized["visitor_response_contract"]["gold_star_admission"] is False
    assert finalized["source_adjudication"]["status"] == "not_completed"
    assert finalized["source_adjudication"]["visitor_candidate_released"] is False
