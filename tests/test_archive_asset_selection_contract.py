"""Regression coverage for primary/secondary Archive asset-selection reasoning."""
import general_guide_composition as composition
from archive_asset_selection_contract import build_archive_asset_selection_instruction, evaluate_archive_asset_selection_response, is_archive_asset_selection_question

QUESTION = ("A visitor asks a broad question that could be answered by several Archive assets. "
            "How should USE identify the most relevant starting asset and distinguish it from useful secondary references?")
GOOD = ("First identify the visitor's actual task, core question, scope, context, and intended next action. "
        "Retrieve bounded candidates and assess direct answerability, canonical authority, specificity, source fit, "
        "and evidence; retrieval rank, score, or shared keywords alone are not enough. Select one primary starting "
        "asset because it most directly addresses the central question, and explain why. Secondary references should "
        "have distinct roles such as context, contrast, method, implication, or limitation, and should add material "
        "support beyond the primary. Keep direct Archive claims tied to their source, identify cross-source synthesis "
        "as synthesis, and keep orientation separate. If evidence cannot establish a defensible primary, say so and "
        "ask one focused clarification rather than inventing a hierarchy or forcing a doorway.")


def test_exact_use_meta_question_receives_selection_contract():
    assert is_archive_asset_selection_question(QUESTION)
    assert build_archive_asset_selection_instruction(QUESTION)
    report = evaluate_archive_asset_selection_response(QUESTION, GOOD)
    assert report["passed"], report["missing"]


def test_guide_wording_variant_is_covered():
    assert is_archive_asset_selection_question("How should the Guide choose a primary Archive asset and distinguish secondary references?")


def test_actual_subject_question_does_not_trigger_meta_method_contract():
    assert not is_archive_asset_selection_question("Which Archive resources explain soil regeneration and nutrient cycling?")


def test_unrelated_technical_asset_selection_is_not_captured():
    assert not is_archive_asset_selection_question("How should USE select an image asset for a CSS component?")


def test_guide_design_question_records_authorized_omission():
    query = "How should USE identify the best starting asset for a broad Archive question?"
    assert composition._is_guide_design_question(query)
    result = composition._apply_authorized_guide_design_doorway_omission({
        "doorway_title": "Tangential resource", "doorway_url": "https://geralddaquila.com/tangential/"
    })
    assert result["doorway_decision"] == "omit"
    assert result["doorway_selection_status"] == "AUTHORIZED_OMISSION"
    assert result["doorway_selection_source"] == "living_archive_answer_doorway_standard_guide_design_meta_question"
    assert result["doorway_selection_evaluated"] is True
    assert result["doorway_title"] == "" and result["doorway_url"] == ""


def test_incomplete_answer_is_rejected_by_contract():
    report = evaluate_archive_asset_selection_response(QUESTION, "Use the most relevant asset and then add related references. Keep the answer clear.")
    assert not report["passed"]
    assert "primary_asset_justification" in report["missing"]
