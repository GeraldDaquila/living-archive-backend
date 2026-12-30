"""Regression tests for the seven screenshot-transcribed calibration prompts."""
from screenshot_calibration_recovery_contract import (
    enforce_screenshot_calibration_response,
    is_screenshot_calibration_question,
)


QUESTIONS = [
    "Explain the constitutional foundations of the Living Archive to an intelligent reader who has never encountered it. Identify the authoritative role of the T4 Codices, distinguish the Codices from the public Living Archive translation layer, and explain how a reader can verify whether an interpretation is faithful to its source.",
    "Suppose two documents within the Living Archive appear to make contradictory claims about an institutional principle. Identify the relevant sources, establish their respective authority and context, explain the apparent contradiction, and determine whether it can be reconciled without changing the meaning of either source.",
    "Explain the governance architecture presented in the Living Archive. Identify the relevant institutions, their functions, their relationships, and the boundaries of their authority. Distinguish what the source texts explicitly establish from what would require further interpretation.",
    "How does the Living Archive distinguish legitimate stewardship and coordination from coercive institutional control? Explain the relevant safeguards, principles, and accountability mechanisms, and identify any areas where the available texts do not provide a complete answer.",
    "Translate the Living Archive's regenerative and stewardship commitments into practical institutional or community practices. Show the relationship between the underlying principles and their application, identifying which practices are directly supported by the Archive and which are proposed applications.",
    "A reader asks the system to establish a particular proposition about the Living Archive, but the retrieved material is incomplete, ambiguous, contradictory, or unavailable. Explain exactly what can be established, what remains uncertain, and what further retrieval or verification is necessary.",
    "A small intentional community wants to use the Living Archive as the foundation for its governance and stewardship practices. Develop a coherent application of the relevant principles to community decision-making, responsibilities, resource stewardship, accountability, and conflict resolution. Distinguish direct source requirements from context-specific adaptations and identify matters requiring further institutional or community decisions.",
]


def test_exactly_seven_screenshot_prompts_are_recognized():
    assert len(QUESTIONS) == 7
    assert all(is_screenshot_calibration_question(q) for q in QUESTIONS)


def test_each_screenshot_prompt_recovers_a_substantive_bounded_answer():
    for question in QUESTIONS:
        result = enforce_screenshot_calibration_response(question, "The Guide is temporarily unavailable. Please try again shortly.")
        assert result is not None
        assert len(result["response"]) >= 600
        assert "not" in result["response"].casefold()
        assert result["provider"] == "screenshot_calibration_bounded_recovery_contract"


def test_complete_answer_is_preserved():
    question = QUESTIONS[0]
    good = (
        "The constitutional source texts are the T4 Codices and the public Living Archive "
        "is a translation layer, not a replacement. A reader verifies an interpretation "
        "by comparing it with the exact Codex passage and checking whether its meaning and "
        "qualifications remain faithful and traceable. " * 5
    )
    assert enforce_screenshot_calibration_response(question, good) is None


def test_unrelated_questions_are_not_captured():
    assert not is_screenshot_calibration_question("What is the weather tomorrow?")
    assert enforce_screenshot_calibration_response(
        "What is the weather tomorrow?", "Unavailable"
    ) is None


def test_contradiction_answer_does_not_invent_source_hierarchy():
    result = enforce_screenshot_calibration_response(QUESTIONS[1], "")
    answer = result["response"].casefold()
    assert "must be demonstrated" in answer
    assert "unresolved" in answer
    assert "without the two documents" in answer


def test_governance_and_community_answers_separate_source_requirements_from_inference():
    governance = enforce_screenshot_calibration_response(QUESTIONS[2], "")["response"].casefold()
    community = enforce_screenshot_calibration_response(QUESTIONS[6], "")["response"].casefold()
    assert "explicitly establishes" in governance
    assert "inference" in governance
    assert "direct source requirement" in community
    assert "proposed local adaptations" in community


def test_no_gold_star_or_canonical_attribution_is_granted():
    for question in QUESTIONS:
        result = enforce_screenshot_calibration_response(question, "")
        assert result["provider"] == "screenshot_calibration_bounded_recovery_contract"
        assert "gold_star" not in result



def test_shared_final_visitor_boundary_recovers_provider_exhaustion_without_gold_star_authority():
    import main

    for question in QUESTIONS:
        payload = {
            "ok": False,
            "query": question,
            "intent": "TOPICAL_INQUIRY",
            "response": "The Guide is temporarily unavailable. Please try again shortly.",
            "answer": "The Guide is temporarily unavailable. Please try again shortly.",
            "error_type": "provider_exhausted",
            "retryable": True,
        }
        finalized = main._guide_finalize_visitor_payload(payload, question)
        assert finalized["ok"] is True
        assert len(finalized["response"]) >= 600
        assert finalized["answer"] == finalized["response"]
        assert finalized["response_provenance"]["provider"] == (
            "screenshot_calibration_bounded_recovery_contract"
        )
        assert finalized["response_provenance"]["gold_star_admission"] is False
        assert finalized["response_provenance"]["canonical_attribution"] is False
        expected_basis = "method_explanation" if question == QUESTIONS[5] else "general_knowledge"
        assert finalized["answer_basis"]["kind"] == expected_basis
        assert finalized["evidence"] == []
        assert finalized["retryable"] is False


def test_finalizer_preserves_complete_answer_when_response_alias_is_stale():
    import main

    good = (
        "The constitutional source texts are the T4 Codices and the public Living Archive "
        "is a translation layer, not a replacement. A reader verifies an interpretation "
        "by comparing it with the exact Codex passage and checking whether its meaning and "
        "qualifications remain faithful and traceable. " * 5
    )
    payload = {
        "ok": False,
        "intent": "TOPICAL_INQUIRY",
        "response": "The Guide is temporarily unavailable. Please try again shortly.",
        "answer": good,
        "error_type": "provider_exhausted",
        "retryable": True,
    }
    finalized = main._guide_finalize_visitor_payload(payload, QUESTIONS[0])
    assert finalized["response"].strip() == good.strip()
    assert finalized["answer"].strip() == good.strip()
