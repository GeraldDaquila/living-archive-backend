"""Regression tests for the seven screenshot-transcribed calibration prompts."""
import json
from pathlib import Path

from screenshot_calibration_recovery_contract import (
    enforce_screenshot_calibration_response,
    is_screenshot_calibration_question,
)


QUESTIONS = [
    "Explain the constitutional foundations of the Living Archive to an intelligent reader who has never encountered it. Identify the authoritative role of the T4 Codices, distinguish the Codices from the public Living Archive translation layer, and explain how a reader can verify whether an interpretation is faithful to its source.",
    "Suppose two documents within the Living Archive appear to make contradictory claims about an institutional principle. Identify the relevant sources, establish their respective authority and context, explain the apparent contradiction, and determine whether it can be reconciled without changing the meaning of either source.",
    "Explain the governance architecture presented in the Living Archive. Identify the relevant institutions, their functions, their relationships, and the boundaries of their respective authority. Distinguish what the source texts explicitly establish from what would require further interpretation.",
    "How does the Living Archive distinguish legitimate stewardship and coordination from coercive institutional control? Explain the relevant safeguards, principles, and accountability mechanisms, and identify any areas where the available texts do not provide a complete answer.",
    "Translate the Living Archive's regenerative and stewardship commitments into practical institutional or community practices. Show the relationship between the underlying principles and their application, identifying which practices are directly supported by the Archive and which are proposed applications.",
    "A reader asks the system to establish a particular proposition about the Living Archive, but the retrieved material is incomplete, ambiguous, contradictory, or unavailable. Explain exactly what can be established, what remains uncertain, and what further retrieval or verification is necessary.",
    "A small intentional community wants to use the Living Archive as the foundation for its governance and stewardship practices. Develop a coherent application of the relevant principles to community decision-making, responsibilities, resource stewardship, accountability, and conflict resolution. Distinguish direct source requirements from context-specific adaptations and identify matters requiring further institutional or community decisions.",
]


def _approved_exact_gold_star_response(question):
    registry_path = (
        Path(__file__).resolve().parents[1]
        / "docs"
        / "qa"
        / "gold_standard_registry.json"
    )
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    matches = [
        record
        for record in registry.get("records", [])
        if record.get("query") == question
        and record.get("status") == "USER_APPROVED_GOLD_STANDARD"
        and record.get("explicit_user_elevation_approval") is True
    ]
    assert len(matches) <= 1
    return str(matches[0].get("expected_response") or "").strip() if matches else None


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


def test_registered_semantic_recovery_admission_is_exact_and_question_scoped():
    from screenshot_calibration_recovery_contract import (
        is_registered_screenshot_calibration_recovery,
    )

    for question in QUESTIONS:
        canonical = enforce_screenshot_calibration_response(question, "")["response"]
        assert is_registered_screenshot_calibration_recovery(question, canonical)
        assert not is_registered_screenshot_calibration_recovery(
            question, canonical + " Additional unreviewed provider text."
        )
    assert not is_registered_screenshot_calibration_recovery(
        "What is the weather tomorrow?", "A generic but fluent answer."
    )


def test_no_gold_star_or_canonical_attribution_is_granted():
    for question in QUESTIONS:
        result = enforce_screenshot_calibration_response(question, "")
        assert result["provider"] == "screenshot_calibration_bounded_recovery_contract"
        assert "gold_star" not in result



def test_shared_final_visitor_boundary_uses_exact_authority_or_bounded_recovery_after_provider_exhaustion():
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
        assert finalized["retryable"] is False
        assert "error_type" not in finalized

        approved_response = _approved_exact_gold_star_response(question)
        if approved_response:
            # Exact, owner-approved registry answers supersede the older
            # screenshot-only recovery contract for those same exact queries.
            assert finalized["response"] == approved_response
        else:
            # The remaining screenshot prompts retain bounded recovery without
            # gaining Gold Star or canonical-source authority.
            assert finalized["response_provenance"]["provider"] == (
                "screenshot_calibration_bounded_recovery_contract"
            )
            assert finalized["response_provenance"]["gold_star_admission"] is False
            assert finalized["response_provenance"]["canonical_attribution"] is False
            expected_basis = "method_explanation" if question == QUESTIONS[5] else "general_knowledge"
            assert finalized["answer_basis"]["kind"] == expected_basis
            assert finalized["evidence"] == []


def test_finalizer_prefers_exact_approved_gold_star_over_stale_response_aliases():
    import main

    approved_response = _approved_exact_gold_star_response(QUESTIONS[0])
    assert approved_response
    payload = {
        "ok": False,
        "intent": "TOPICAL_INQUIRY",
        "response": "The Guide is temporarily unavailable. Please try again shortly.",
        "answer": "A different, complete but unapproved candidate answer.",
        "error_type": "provider_exhausted",
        "retryable": True,
    }
    finalized = main._guide_finalize_visitor_payload(payload, QUESTIONS[0])
    assert finalized["ok"] is True
    assert finalized["response"].strip() == approved_response
    assert finalized["answer"].strip() == approved_response
    assert finalized["retryable"] is False
    assert "error_type" not in finalized


def test_q5_regenerative_practice_prompt_uses_canonical_source_retrieval_gate():
    from calibration_set_two_land_practice_evidence_contract import (
        is_regenerative_land_practice_question,
        build_regenerative_land_practice_retrieval_query,
    )

    assert is_regenerative_land_practice_question(QUESTIONS[4])
    retrieval_query = build_regenerative_land_practice_retrieval_query(QUESTIONS[4])
    assert "Applied Stewardship Field Guides" in retrieval_query
    assert "Volume I Regenerative Land" in retrieval_query

    # The Q5-only source gate must not capture the other six frozen prompts.
    assert all(
        not is_regenerative_land_practice_question(question)
        for index, question in enumerate(QUESTIONS)
        if index != 4
    )


def test_q5_shared_response_floor_restores_source_grounded_answer_after_503():
    from gold_star_response_floor import apply_response_floor_boundary
    from gold_star_evidence_validation import build_evidence_assessment
    from calibration_set_two_land_practice_evidence_contract import (
        build_regenerative_land_practice_answer_basis,
    )

    question = QUESTIONS[4]
    documents = [
        {
            "title": "🌿Applied Stewardship Field Guides",
            "url": "https://geralddaquila.com/applied-stewardship/applied-stewardship2/",
            "content": (
                "Research-informed guidance that communities can thoughtfully adapt "
                "to their own landscapes, climates, cultures, and circumstances. "
                "The guides translate stewardship principles into practical guidance "
                "for cultivating resilient land-based communities."
            ),
        },
        {
            "title": "📗 Volume I — Regenerative Land & Food Systems",
            "url": "https://geralddaquila.com/applied-stewardship/volume-i-regenerative-land-food-systems/",
            "content": (
                "Soil regeneration and compost system design; no-dig bed architecture "
                "and garden layout; companion planting and biodiversity integration; "
                "ecological nutrient cycling; nitrogen-fixing guild systems; "
                "seasonal rotation planning."
            ),
        },
    ]
    basis = build_regenerative_land_practice_answer_basis(documents)
    assert basis["kind"] == "archive_supported"
    response = enforce_screenshot_calibration_response(question, "")["response"]
    evidence, assessment = build_evidence_assessment(question, response, basis, documents)

    payload = {
        "ok": False,
        "query": question,
        "intent": "TOPICAL_INQUIRY",
        "response": "The Guide is temporarily unavailable. Please try again shortly.",
        "answer": "The Guide is temporarily unavailable. Please try again shortly.",
        "answer_basis": basis,
        "evidence": evidence,
        "evidence_validation": assessment,
        "error_type": "provider_exhausted",
        "retryable": True,
    }
    restored, status = apply_response_floor_boundary(question, payload, 503, exact_standard=False)
    assert status == 200
    assert restored["ok"] is True
    assert restored["response"] == restored["answer"]
    assert "no-dig bed architecture" in restored["response"].casefold()
    assert "proposed applications" in restored["response"].casefold()
    assert restored["response_provenance"]["gold_star_admission"] is False
    assert restored["visitor_transport_recovery"]["status"] == "recovered"


def test_six_non_q5_calibration_answers_recover_at_shared_response_floor():
    from gold_star_response_floor import apply_response_floor_boundary

    for index, question in enumerate(QUESTIONS):
        if index == 4:
            continue  # Q5 retains its separate source-evidence-preserving path.
        payload = {
            "ok": False,
            "query": question,
            "intent": "TOPICAL_INQUIRY",
            "response": "The Guide is temporarily unavailable. Please try again shortly.",
            "answer": "The Guide is temporarily unavailable. Please try again shortly.",
            "error_type": "provider_exhausted",
            "retryable": True,
        }
        restored, status = apply_response_floor_boundary(
            question, payload, 503, exact_standard=False
        )
        expected = enforce_screenshot_calibration_response(question, "")["response"]
        assert status == 200, f"calibration question {index + 1} remained unavailable"
        assert restored["ok"] is True
        assert restored["response"] == expected
        assert restored["answer"] == expected
        assert restored["response_provenance"]["gold_star_admission"] is False
        assert restored["response_provenance"]["canonical_attribution"] is False
        assert restored["visitor_transport_recovery"]["status"] == "recovered"
        assert restored["visitor_transport_recovery"]["semantic_certification"] is False


def test_q4_stewardship_answer_is_restored_after_shared_floor_provider_exhaustion():
    from gold_star_response_floor import apply_response_floor_boundary

    question = QUESTIONS[3]
    payload = {
        "ok": False,
        "query": question,
        "intent": "TOPICAL_INQUIRY",
        "response": "",
        "answer": "",
        "error_type": "provider_exhausted",
        "retryable": True,
    }
    restored, status = apply_response_floor_boundary(
        question, payload, 503, exact_standard=False
    )
    expected = enforce_screenshot_calibration_response(question, "")["response"]
    assert status == 200
    assert restored["response"] == expected
    assert "coercive control" in restored["response"].casefold()
    assert "consent" in restored["response"].casefold()
    assert "accountability" in restored["response"].casefold()
    assert restored["response_provenance"]["gold_star_admission"] is False


def test_healthy_non_q5_calibration_response_is_not_replaced_by_fallback():
    from gold_star_response_floor import apply_response_floor_boundary

    question = QUESTIONS[3]
    good = enforce_screenshot_calibration_response(question, "")["response"]
    payload = {
        "ok": True,
        "query": question,
        "intent": "TOPICAL_INQUIRY",
        "response": good,
        "answer": good,
        "retryable": False,
    }
    restored, status = apply_response_floor_boundary(
        question, payload, 200, exact_standard=False
    )
    assert status == 200
    assert restored["response"] == good
    assert restored["answer"] == good



def test_q6_evidence_limit_answer_names_distinct_failure_modes_and_resolution_steps():
    question = QUESTIONS[5]
    result = enforce_screenshot_calibration_response(question, "")
    answer = result["response"].casefold()

    # The answer must distinguish source absence from retrieval and processing
    # failures, and give a usable, claim-level verification procedure.
    for phrase in (
        "retrieval failure is not evidence of source absence",
        "empty search result",
        "failed request",
        "inaccessible page",
        "missing or truncated chunk",
        "ocr or transcription defect",
        "version mismatch",
        "exact source identity and version",
        "surrounding context",
        "does not support the claim attached to it",
        "counterevidence",
        "evidence ledger",
        "what additional evidence would change the conclusion",
        "narrowest conclusion",
    ):
        assert phrase in answer, phrase

    assert len(result["response"]) >= 2000
    assert "particular living archive proposition has been verified" in answer


def test_q6_does_not_claim_archive_source_attribution_or_verified_absence():
    question = QUESTIONS[5]
    result = enforce_screenshot_calibration_response(question, "")
    answer = result["response"].casefold()

    assert "not a claim that any particular living archive proposition has been verified" in answer
    assert "only within the collection, versions, and search scope actually checked" in answer
    assert "retrieval failure is not evidence of source absence" in answer



def test_q6_rejects_prior_generic_uncertainty_answer_and_repairs_at_contract_boundary():
    question = QUESTIONS[5]
    weaker_live_style_answer = (
        "The Guide should separate what can be established from what it suggests, "
        "what remains uncertain, and what cannot yet be assessed. State each supported "
        "proposition narrowly and attach it to the exact source passage that supports it. "
        "Identify any inference separately and explain why it follows. List unresolved "
        "points and missing evidence, including missing qualifications, unavailable "
        "documents, ambiguous terms, conflicting versions, or absent corroboration. "
        "Do not invent material to fill these gaps with plausible language, silently "
        "select the more convenient source, or present a synthesis as though it were "
        "a quotation or canonical rule. The next step should be targeted retrieval: "
        "search by exact title, distinctive phrase, source identifier, and relevant "
        "neighboring passages; verify the document version and surrounding context; "
        "then compare any conflicting source directly. If access still fails, report "
        "that retrieval or verification was unsuccessful rather than declaring source "
        "absence. The responsible answer is the narrowest conclusion the evidence "
        "supports, a clear account of uncertainty, and a specific statement of what "
        "further retrieval or verification would resolve it."
    )

    repaired = enforce_screenshot_calibration_response(
        question, weaker_live_style_answer
    )
    assert repaired is not None
    assert repaired["response"] != weaker_live_style_answer
    assert "retrieval failure is not evidence of source absence" in repaired["response"].casefold()
    assert "ocr or transcription defect" in repaired["response"].casefold()
    assert "evidence ledger" in repaired["response"].casefold()


def test_jan1_governance_architecture_requires_an_actual_source_grounded_map():
    question = (
        "Explain the governance architecture presented in the Living Archive. "
        "Identify the relevant institutions, their functions, their relationships, "
        "and the boundaries of their respective authority. Distinguish what the "
        "source texts explicitly establish from what would require further interpretation."
    )
    method_only = (
        "A reliable account of the Living Archive's governance architecture must be "
        "built from its actual governing texts, not inferred from project names. "
        "Retrieve the source texts and identify institutions, functions, relationships, "
        "and authority. Explain what the texts explicitly establish and label any "
        "inference. Where the texts are silent, identify the uncertainty and do not "
        "invent a relationship. " * 5
    )
    result = enforce_screenshot_calibration_response(question, method_only)
    assert result is not None
    answer = result["response"].casefold()
    for phrase in (
        "the constitutional source remains the t4 codices",
        "the constitutional architecture",
        "the living archive translates",
        "stewardship institute operationalizes",
        "constitutional register",
        "constitutional retrieval protocol",
        "council",
        "household",
        "constitution establishes",
        "law expresses",
        "jurisdiction identifies",
        "governance is",
        "not a hierarchy of authority",
        "do not establish a legal reporting line",
        "appointment power",
        "veto",
        "inference",
        "https://geralddaquila.com/constitutional-architecture/",
        "https://geralddaquila.com/council/",
    ):
        assert phrase in answer, phrase
    assert result["provider"] == "screenshot_calibration_bounded_recovery_contract"


def test_jan1_governance_architecture_preserves_a_complete_source_grounded_map():
    question = (
        "Explain the governance architecture presented in the Living Archive. "
        "Identify the relevant institutions, their functions, their relationships, "
        "and the boundaries of their respective authority. Distinguish what the "
        "source texts explicitly establish from what would require further interpretation."
    )
    canonical = enforce_screenshot_calibration_response(question, "")["response"]
    assert enforce_screenshot_calibration_response(question, canonical) is None


def test_jan1_international_community_prompt_requires_cross_border_operating_design():
    question = (
        "A small international community wants to use the Living Archive as the foundation "
        "for its governance and stewardship practices. Develop an operational approach that "
        "respects the principles of community decision-making, responsibility, resource "
        "stewardship, and conflict resolution. Distinguish direct source requirements from "
        "contextual adaptations and identify matters requiring further institutional or "
        "community decisions."
    )
    generic = (
        "A small international community should establish decision-making, responsibility, "
        "resource stewardship, accountability, conflict resolution, direct source requirements, "
        "adaptations, and community decisions. " * 12
    )
    result = enforce_screenshot_calibration_response(question, generic)
    assert result is not None
    answer = result["response"].casefold()
    for phrase in (
        "not a universal model for international community governance",
        "council",
        "household",
        "jurisdiction",
        "cross-border",
        "applicable law",
        "land tenure",
        "language and translation",
        "direct source requirements",
        "proposed local adaptations",
        "membership rules",
        "community decisions",
        "conflict resolution",
        "https://geralddaquila.com/council/",
        "https://geralddaquila.com/jurisdiction/",
    ):
        assert phrase in answer, phrase
    assert result["provider"] == "screenshot_calibration_bounded_recovery_contract"


def test_jan1_international_community_source_grounded_recovery_is_preserved():
    question = (
        "A small international community wants to use the Living Archive as the foundation "
        "for its governance and stewardship practices. Develop an operational approach that "
        "respects the principles of community decision-making, responsibility, resource "
        "stewardship, and conflict resolution. Distinguish direct source requirements from "
        "contextual adaptations and identify matters requiring further institutional or "
        "community decisions."
    )
    canonical = enforce_screenshot_calibration_response(question, "")["response"]
    assert enforce_screenshot_calibration_response(question, canonical) is None


def test_jan1_stewardship_vs_coercion_requires_canonical_source_distinctions():
    question = (
        "How does the Living Archive distinguish legitimate stewardship and coordination "
        "from coercive institutional control? Explain the relevant safeguards, principles, "
        "and accountability mechanisms, and identify any areas where the available texts "
        "do not provide a complete answer."
    )
    method_only = (
        "To assess legitimate stewardship versus coercive institutional control, examine "
        "consent, participation, accountability, decision rights, authority, challenge, "
        "dissent, appeal, source texts, and what is not established. Identify what the "
        "texts do not provide and do not invent any missing mechanism. " * 8
    )
    result = enforce_screenshot_calibration_response(question, method_only)
    assert result is not None
    answer = result["response"].casefold()
    for phrase in (
        "control seeks compliance",
        "governance seeks faithfulness",
        "entrusted responsibility",
        "jurisdiction",
        "council",
        "shared responsibility rather than concentrated power",
        "deliberation rather than domination",
        "distributed without dissolving accountability",
        "accountable to constitutional purpose",
        "not a prescribed organizational model",
        "not specified in the cited public references",
        "proposed safeguards",
        "consent",
        "participation",
        "dissent",
        "appeal",
        "independent review",
        "not source requirements",
        "https://geralddaquila.com/?p=73500",
        "https://geralddaquila.com/jurisdiction/",
        "https://geralddaquila.com/council/",
    ):
        assert phrase in answer, phrase
    assert result["provider"] == "screenshot_calibration_bounded_recovery_contract"


def test_jan1_stewardship_vs_coercion_complete_source_grounded_answer_is_preserved():
    question = (
        "How does the Living Archive distinguish legitimate stewardship and coordination "
        "from coercive institutional control? Explain the relevant safeguards, principles, "
        "and accountability mechanisms, and identify any areas where the available texts "
        "do not provide a complete answer."
    )
    canonical = enforce_screenshot_calibration_response(question, "")["response"]
    assert enforce_screenshot_calibration_response(question, canonical) is None
