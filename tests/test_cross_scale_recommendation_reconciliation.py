from cross_scale_recommendation_reconciliation import (
    build_cross_scale_reconciliation_plan,
    cross_scale_reconciliation_recovery,
    enforce_cross_scale_reconciliation_payload,
    has_cross_scale_reconciliation_method,
    is_cross_scale_recommendation_reconciliation_question,
)


QUERY = (
    "Two Archive texts offer different recommendations because one addresses "
    "local repair and the other civilizational redesign. How should the Guide "
    "test whether they conflict, complement one another, or apply at different scales?"
)


def test_exact_visitor_question_is_classified_as_recommendation_reconciliation():
    assert is_cross_scale_recommendation_reconciliation_question(QUERY)


def test_plan_requires_source_fidelity_and_all_relationship_classes():
    plan = build_cross_scale_reconciliation_plan(QUERY)
    assert plan is not None
    assert plan["task_class"] == "cross_scale_archive_recommendation_reconciliation"
    instruction = plan["composition_instruction"].casefold()
    for phrase in (
        "retrieve and verify both canonical source identities",
        "do not presume",
        "genuine conflict",
        "complementarity",
        "nested or cross-scale application",
        "sequencing",
        "conditional alternatives",
        "evidence that could falsify",
        "if either source body is unavailable",
    ):
        assert phrase in instruction


def test_method_recovery_is_complete_without_inventing_source_positions():
    answer = cross_scale_reconciliation_recovery()
    assert has_cross_scale_reconciliation_method(answer)
    assert "does not identify the two texts" in answer
    assert "no conclusion" in answer


def test_final_composition_boundary_recovers_generic_response_standards_refusal():
    payload = {
        "response": (
            "The Guide could not provide an answer that met its response standards. "
            "Please try rephrasing your question."
        ),
        "answer": (
            "The Guide could not provide an answer that met its response standards. "
            "Please try rephrasing your question."
        ),
        "answer_basis": {"kind": "unknown"},
        "recommendation": None,
    }
    corrected = enforce_cross_scale_reconciliation_payload(QUERY, payload)
    assert corrected is not payload
    assert has_cross_scale_reconciliation_method(corrected["response"])
    assert corrected["response"] == corrected["answer"]
    assert corrected["processing"] == "cross_scale_recommendation_reconciliation_recovery"
    assert corrected["answer_basis"]["kind"] == "general_knowledge"
    assert corrected["recommendation"] is None
    assert corrected["_provider_execution_verified"] is False


def test_final_composition_boundary_preserves_a_complete_answer():
    answer = cross_scale_reconciliation_recovery()
    payload = {"response": answer, "answer_basis": {"kind": "general_knowledge"}}
    assert enforce_cross_scale_reconciliation_payload(QUERY, payload) is payload


def test_classifier_does_not_capture_generic_cross_scale_or_simple_contrast_questions():
    assert not is_cross_scale_recommendation_reconciliation_question(
        "How do local actions connect to civilizational patterns without reducing one to the other?"
    )
    assert not is_cross_scale_recommendation_reconciliation_question(
        "What are the differences between two Archive passages about stewardship?"
    )
    assert not is_cross_scale_recommendation_reconciliation_question(
        "How should two recommendations be compared when they address different scales?"
    )


def test_composition_seam_wires_instruction_and_final_boundary():
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "general_guide_composition.py").read_text(
        encoding="utf-8"
    )
    assert "build_cross_scale_reconciliation_plan(question)" in source
    assert "+ cross_scale_reconciliation_instruction" in source
    assert "enforce_cross_scale_reconciliation_payload(question, candidate)" in source



def test_original_screenshot_failure_is_preserved_as_immutable_near_miss():
    import json
    from pathlib import Path

    fixture_path = (
        Path(__file__).resolve().parent
        / "fixtures"
        / "general-guide-cross-scale-archive-recommendation-reconciliation-nearmiss-2026-11-30.json"
    )
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    assert fixture["classification"] == "immutable_near_miss"
    assert fixture["query"] == QUERY
    assert fixture["response"] == (
        "The Guide could not provide an answer that met its response standards. "
        "Please try rephrasing your question."
    )
    assert fixture["source"]["preservation"].startswith("Immutable original visitor response")



def test_provider_exhaustion_has_a_bounded_cross_scale_recovery_before_generic_none():
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "general_guide_composition.py").read_text(
        encoding="utf-8"
    )
    recovery_gate = "if cross_scale_reconciliation_plan is not None:"
    provider_fallback = "recovery=\"cross_scale_recommendation_reconciliation\""
    generic_none = "        return None"
    gate_index = source.index(recovery_gate)
    fallback_index = source.index(provider_fallback, gate_index)
    generic_none_index = source.index(generic_none, fallback_index)
    assert gate_index < fallback_index < generic_none_index
    assert '"response": cross_scale_reconciliation_recovery()' in source[gate_index:generic_none_index]



def test_provider_exhaustion_recovery_precedes_generic_conceptual_relationship_fallback():
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "general_guide_composition.py").read_text(
        encoding="utf-8"
    )
    gate = source.index("if cross_scale_reconciliation_plan is not None:")
    fallback = source.index("relationship_recovery =")
    assert gate < fallback


 
def test_gold_star_fixture_matches_the_actual_live_screenshot_doorway_and_published_permalink():
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    fixture = json.loads(
        (root / "tests/fixtures/general-guide-cross-scale-archive-recommendation-reconciliation-gold-star-2026-11-30.json")
        .read_text(encoding="utf-8")
    )
    registry = json.loads(
        (root / "docs/qa/gold_star_registry.json").read_text(encoding="utf-8")
    )
    record = next(
        item for item in registry["records"]
        if item["benchmark_id"] == "general-guide-cross-scale-archive-recommendation-reconciliation-2026-11-30"
    )
    verification = fixture["live_render_verification"]

    assert record["expected_doorway"]["title"] == fixture["doorway"]["title"] == "Fractal Systems Diagnostic"
    assert record["expected_doorway"]["url"] == fixture["doorway"]["url"] == "https://geralddaquila.com/fractal-systems-diagnostic/"
    assert record["provenance"]["live_render_verification"] == verification
    assert record["provenance"]["doorway_verification"]["wordpress_page_id"] == 76596
    assert record["provenance"]["doorway_verification"]["wordpress_status"] == "publish"
    assert verification["doorway_title"] == fixture["doorway"]["title"]
    assert verification["doorway_url"] == fixture["doorway"]["url"]
    assert verification["visitor_question"] == QUERY
    assert verification["doorway_card_text"] == (\n        "This resource offers a related perspective on the question you have raised and a useful next step if you would like to explore the topic further in the Living Archive."\n    )
    assert verification["screenshot_sha256"] == "7589dbe8df2ef665ead9c8e980e8759750eb1c46706d3e4761fee62d6b102105"
    assert verification["status"] == "USER_SUPPLIED_POST_ADMISSION_LIVE_VISITOR_SCREENSHOT_REVIEWED"
    assert any("CONTINUE EXPLORING" in item for item in verification["visual_contract"])
    assert any("published WordPress page 76596" in item for item in verification["visual_contract"])
