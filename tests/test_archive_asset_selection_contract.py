"""Regression coverage for multi-asset synthesis and traceable Archive navigation."""
import json
from pathlib import Path

import general_guide_composition as composition
from archive_asset_selection_contract import (
    build_archive_asset_selection_instruction,
    build_archive_asset_selection_recovery,
    evaluate_archive_asset_selection_response,
    is_archive_asset_selection_question,
    is_archive_asset_selection_guide_design_question,
)

QUESTION = (
    "A visitor asks a question whose answer requires connecting three Archive assets "
    "that address different parts of the problem. How should USE establish the connection "
    "and provide a traceable navigation path?"
)

NEARMISS_PATH = Path(
    "tests/fixtures/general-guide-multi-asset-synthesis-navigation-nearmiss-2026-11-30.json"
)

GOOD = build_archive_asset_selection_recovery(QUESTION)


def test_exact_three_asset_navigation_question_is_recognized():
    assert is_archive_asset_selection_question(QUESTION)
    assert is_archive_asset_selection_guide_design_question(QUESTION)

def test_multi_asset_question_bypasses_composition_cache():
    assert composition._requires_fresh_provider_composition(QUESTION)


def test_instruction_requires_actual_content_roles_synthesis_and_verified_ordered_links():
    instruction = build_archive_asset_selection_instruction(QUESTION)
    for required in (
        "actual asset content",
        "source-role map",
        "cross-source synthesis",
        "verified canonical title and URL",
        "recommended reading order",
        "omit the unsupported item",
        "never pad the path",
    ):
        assert required in instruction


def test_recovery_is_a_complete_method_answer_and_passes_contract():
    report = evaluate_archive_asset_selection_response(QUESTION, GOOD)
    assert report["passed"], report["missing"]


def test_recovery_uses_real_paragraph_boundaries_not_literal_escape_sequences():
    assert "\\n\\n" not in GOOD
    assert "\n\n" in GOOD


def test_incomplete_generic_essay_is_rejected():
    report = evaluate_archive_asset_selection_response(
        QUESTION,
        "USE should connect relevant Archive resources and explain the issue clearly.",
    )
    assert not report["passed"]
    assert "distinct_source_roles" in report["missing"]
    assert "ordered_navigation_path" in report["missing"]
    assert "canonical_link_verification" in report["missing"]


def test_actual_subject_question_is_not_misclassified_as_guide_design():
    assert not is_archive_asset_selection_question(
        "Which Archive resources explain soil regeneration and nutrient cycling?"
    )


def test_unrelated_technical_asset_selection_is_not_captured():
    assert not is_archive_asset_selection_question(
        "How should USE select an image asset for a CSS component?"
    )


def test_existing_primary_secondary_asset_selection_question_remains_covered():
    prior = (
        "A visitor asks a broad question that could be answered by several Archive assets. "
        "How should USE identify the most relevant starting asset and distinguish it from "
        "useful secondary references?"
    )
    assert is_archive_asset_selection_question(prior)
    assert build_archive_asset_selection_instruction(prior)


def test_guide_design_question_omits_self_referential_doorway():
    assert composition._is_guide_design_question(QUESTION)
    result = composition._apply_authorized_guide_design_doorway_omission({
        "doorway_title": "Tangential resource",
        "doorway_url": "https://geralddaquila.com/tangential/",
    })
    assert result["doorway_decision"] == "omit"
    assert result["doorway_selection_status"] == "AUTHORIZED_OMISSION"
    assert result["doorway_title"] == "" and result["doorway_url"] == ""


def test_terminal_response_contract_recovers_incomplete_multi_asset_answer():
    payload = {
        "ok": True,
        "intent": "TOPICAL_INQUIRY",
        "response": "USE should keep source claims and synthesis distinct.",
        "doorway_title": "",
        "doorway_url": "",
    }
    finalized = composition.apply_terminal_response_contract(QUESTION, payload)
    report = evaluate_archive_asset_selection_response(
        QUESTION, finalized["response"]
    )
    assert report["passed"], report["missing"]
    assert finalized["archive_asset_selection_terminal_gate"]["status"] == (
        "deterministic_recovery_applied"
    )
    assert finalized["archive_asset_selection_terminal_gate"]["recovery_validated"] is True
    assert finalized["doorway_title"] == "" and finalized["doorway_url"] == ""


def test_deterministic_recovery_provenance_survives_repeated_terminal_pass():
    payload = {
        "ok": True,
        "intent": "TOPICAL_INQUIRY",
        "response": "USE should keep source claims and synthesis distinct.",
        "doorway_title": "",
        "doorway_url": "",
    }
    first = composition.apply_terminal_response_contract(QUESTION, payload)
    second = composition.apply_terminal_response_contract(QUESTION, first)
    assert second["response"] == first["response"]
    assert second["archive_asset_selection_terminal_gate"]["status"] == (
        "deterministic_recovery_applied"
    )
    assert second["archive_asset_selection_terminal_gate"]["recovery_validated"] is True


def test_terminal_contract_preserves_complete_answer():
    payload = {
        "ok": True,
        "intent": "TOPICAL_INQUIRY",
        "response": GOOD,
        "doorway_title": "",
        "doorway_url": "",
    }
    finalized = composition.apply_terminal_response_contract(QUESTION, payload)
    assert finalized["response"] == GOOD
    assert finalized["archive_asset_selection_terminal_gate"]["status"] == (
        "provider_or_upstream_answer_validated"
    )


def test_navigation_suppression_does_not_bypass_answer_contract():
    payload = {
        "ok": True,
        "intent": "TOPICAL_INQUIRY",
        "response": "USE should keep source claims and synthesis distinct.",
        "navigation_suppressed_by_task_contract": True,
    }
    finalized = composition.apply_terminal_response_contract(QUESTION, payload)
    assert evaluate_archive_asset_selection_response(
        QUESTION, finalized["response"]
    )["passed"]


def test_original_near_miss_is_preserved_byte_for_byte():
    record = json.loads(NEARMISS_PATH.read_text(encoding="utf-8"))
    assert record["status"] == "IMMUTABLE_NEAR_MISS"
    assert record["question"] == QUESTION
    assert record["preservation_rule"].startswith("Do not edit")
    assert "generic" in record["failure"]["kind"].casefold()



def test_approved_gold_star_exemplar_passes_contract_and_preserves_near_miss():
    candidate_path = Path(
        "tests/fixtures/general-guide-multi-asset-synthesis-navigation-candidate-2026-11-30.json"
    )
    candidate = json.loads(candidate_path.read_text(encoding="utf-8"))
    assert candidate["status"] == "APPROVED_GOLD_STAR_RESPONSE_EXEMPLAR"
    assert candidate["approval"]["user_approved"] is True
    assert candidate["approval"]["gold_star"] is True
    assert candidate["approval"]["registry_admission"] is False
    report = evaluate_archive_asset_selection_response(
        candidate["question"], candidate["response"]
    )
    assert report["passed"], report["missing"]
    near_miss = json.loads(NEARMISS_PATH.read_text(encoding="utf-8"))
    assert near_miss["status"] == "IMMUTABLE_NEAR_MISS"
    assert near_miss["failure"]["kind"] == "OFF_QUESTION_GENERIC_ESSAY"
