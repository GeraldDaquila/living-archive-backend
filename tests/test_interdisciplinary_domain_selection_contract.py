from guide_answerability import (
    build_answerability_plan,
    is_interdisciplinary_domain_selection_question,
    interdisciplinary_domain_selection_recovery,
)
from deterministic_answer_recovery import compose_recovery


QUERY = (
    "A question touches psychology, ethics, and governance. "
    "What signals should determine its primary domain and secondary connections?"
)


def test_exact_interdisciplinary_domain_selection_question_is_recognized():
    assert is_interdisciplinary_domain_selection_question(QUERY)


def test_domain_selection_plan_instructs_composition_before_generation():
    plan = build_answerability_plan(QUERY)
    assert plan is not None
    assert plan["task_class"] == "interdisciplinary_domain_selection"
    instruction = plan["composition_instruction"].casefold()
    assert "central object of inquiry" in instruction
    assert "not by counting disciplinary keywords" in instruction
    assert "do not force a single-domain label" in instruction


def test_recovery_distinguishes_psychology_ethics_and_governance():
    answer = interdisciplinary_domain_selection_recovery().casefold()
    assert "psychology is primary" in answer
    assert "ethics is primary" in answer
    assert "governance is primary" in answer
    assert "removal test" in answer
    assert "interdisciplinary" in answer


def test_exact_question_has_provider_independent_recovery():
    answer = compose_recovery(QUERY)
    assert "primary domain" in answer.casefold()
    assert "secondary connections" in answer.casefold()
    assert "removal test" in answer.casefold()


def test_classifier_does_not_capture_ordinary_concept_pair_questions():
    assert not is_interdisciplinary_domain_selection_question(
        "What is the relationship between psychology and ethics?"
    )
    assert not is_interdisciplinary_domain_selection_question(
        "How does governance influence community trust?"
    )


def test_final_visitor_boundary_replaces_live_style_meta_nonanswer():
    from guide_answerability import enforce_answerability_payload

    payload = {
        "response": (
            "Your question does not name a specific topic, so I cannot assign a "
            "primary domain. Please share the specific question so I can classify it directly."
        ),
        "answer": (
            "Your question does not name a specific topic, so I cannot assign a "
            "primary domain. Please share the specific question so I can classify it directly."
        ),
        "answer_basis": {"kind": "archive_supported"},
        "recommendation": {"title": "Unrelated doorway", "url": "https://example.com"},
    }
    corrected = enforce_answerability_payload(QUERY, payload)
    answer = corrected["response"].casefold()
    assert "psychology" in answer
    assert "ethics" in answer
    assert "governance" in answer
    assert "removal test" in answer
    assert "specific question" not in answer
    assert corrected["processing"] == "final_visitor_boundary_interdisciplinary_domain_recovery"
    assert corrected["answer_basis"]["kind"] == "general_knowledge"
    assert corrected["recommendation"] is None


def test_final_visitor_boundary_preserves_substantive_domain_answer():
    from guide_answerability import enforce_answerability_payload

    answer = interdisciplinary_domain_selection_recovery()
    payload = {"response": answer, "answer_basis": {"kind": "general_knowledge"}}
    assert enforce_answerability_payload(QUERY, payload) is payload



def test_final_visitor_boundary_replaces_meta_deflection_even_when_body_is_substantive():
    from guide_answerability import enforce_answerability_payload

    substantive = interdisciplinary_domain_selection_recovery()
    payload = {
        "response": (
            "Your question does not name a specific topic; so no primary domain can be "
            "determined from the wording alone. "
            + substantive
        )
    }
    corrected = enforce_answerability_payload(QUERY, payload)
    answer = corrected["response"].strip()
    assert answer.startswith("The primary domain should be determined")
    assert not answer.casefold().startswith("your question does not name a specific topic")
    assert corrected["processing"] == "final_visitor_boundary_interdisciplinary_domain_recovery"


def test_direct_interdisciplinary_opening_is_accepted_without_recovery():
    from guide_answerability import enforce_answerability_payload

    answer = interdisciplinary_domain_selection_recovery()
    payload = {"response": answer}
    assert enforce_answerability_payload(QUERY, payload) is payload
    assert answer.startswith("The primary domain should be determined")



def test_original_screenshot_response_is_preserved_as_immutable_nearmiss():
    import json
    from pathlib import Path

    fixture_path = (
        Path(__file__).resolve().parent
        / "fixtures"
        / "general-guide-interdisciplinary-domain-selection-nearmiss-2026-11-30.json"
    )
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    assert fixture["classification"] == "immutable_near_miss"
    assert fixture["query"] == QUERY
    assert fixture["response"].startswith(
        "Your question does not name a specific topic, so no primary domain can be determined"
    )
    assert "A topic word alone does not establish domain ownership." in fixture["response"]
    assert fixture["doorway"]["label"] == "Relationship"
    assert fixture["source"]["filename"] == "image(20261130-052929).png"
