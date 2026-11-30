from pathlib import Path
import json

from cultural_symbol_interpretation_contract import (
    build_cultural_symbol_interpretation_instruction,
    evaluate_cultural_symbol_interpretation_response,
    is_cultural_symbol_interpretation_question,
)
from gold_star_semantic_contract import classify_question, evaluate_semantic_contract
from gold_star_question_contract import build_question_contract, validate_question_contract
from general_guide_composition import enforce_response_contracts, apply_terminal_response_contract

ROOT = Path(__file__).resolve().parents[1]
QUESTION = "How should the Guide distinguish a shared cultural symbol’s meaning to a community from an outsider’s interpretation of it?"
NEAR_MISS = ROOT / "tests/fixtures/general-guide-cultural-symbol-interpretation-nearmiss-2026-11-30.json"
CANDIDATE = ROOT / "tests/fixtures/general-guide-cultural-symbol-interpretation-candidate-2026-11-30.md"


def test_original_screenshot_response_is_preserved_as_immutable_near_miss():
    record = json.loads(NEAR_MISS.read_text(encoding="utf-8"))
    assert record["classification"] == "immutable_near_miss"
    assert record["question"] == QUESTION
    assert record["response"].startswith("A community’s shared cultural symbol carries meaning shaped by lived experience")
    assert "does not maintain a formal definition" in record["response"]
    assert record["assessment"]["score"] == 8.8


def test_question_routes_to_cultural_symbol_contract_before_generic_how_should():
    assert is_cultural_symbol_interpretation_question(QUESTION)
    assert classify_question(QUESTION)["type"] == "cultural_symbol_interpretation"
    contract = build_question_contract(QUESTION)
    assert contract["task"]["primary"] == "cultural_symbol_interpretation_candidate"
    assert contract["domain"]["primary"] == "cultural_interpretation_and_community_knowledge"
    assert validate_question_contract(contract)["valid"] is True


def test_provider_instruction_preserves_plurality_and_interpretive_standing():
    instruction = build_cultural_symbol_interpretation_instruction(QUESTION).lower()
    for phrase in ("internal plurality", "not equate community with unanimity", "outsider", "consent", "living archive"):
        assert phrase in instruction


def test_candidate_satisfies_all_interpretive_requirements():
    answer = CANDIDATE.read_text(encoding="utf-8")
    result = evaluate_cultural_symbol_interpretation_response(QUESTION, answer)
    assert result["applicable"] is True
    assert result["failures"] == []


def test_original_near_miss_fails_structural_quality_contract():
    record = json.loads(NEAR_MISS.read_text(encoding="utf-8"))
    result = evaluate_cultural_symbol_interpretation_response(QUESTION, record["response"])
    assert set(result["failures"]) >= {
        "internal_plurality", "non_unanimity_guard", "concrete_example", "evidence_method"
    }


def test_unrelated_questions_do_not_receive_cultural_symbol_instruction():
    assert build_cultural_symbol_interpretation_instruction("What is institutional memory?") == ""


def test_semantic_gate_rejects_outsider_only_or_unanimity_assumption():
    bad = ("The community has one shared meaning. An outsider should simply ask its leader "
           "and then repeat that official interpretation.")
    result = evaluate_cultural_symbol_interpretation_response(QUESTION, bad)
    assert result["passed"] is False
    assert "internal_plurality" in result["failures"]
    assert "non_unanimity_guard" in result["failures"]


def test_candidate_passes_the_shared_semantic_gate_and_has_no_embedded_doorway():
    answer = CANDIDATE.read_text(encoding="utf-8")
    result = evaluate_semantic_contract(QUESTION, {"ok": True, "response": answer})
    assert result["question_type"] == "cultural_symbol_interpretation"
    assert result["hard_failures"] == []
    assert "https://" not in answer


def test_near_miss_is_repaired_at_composition_boundary():
    record = json.loads(NEAR_MISS.read_text(encoding="utf-8"))
    repaired = enforce_response_contracts(QUESTION, record["response"])
    report = evaluate_cultural_symbol_interpretation_response(QUESTION, repaired)
    assert report["passed"] is True
    assert "not a single voice" in repaired.lower()


def test_near_miss_is_repaired_again_at_terminal_visitor_boundary():
    record = json.loads(NEAR_MISS.read_text(encoding="utf-8"))
    payload = {
        "ok": True,
        "response": record["response"],
        "doorway_title": "ARC VII: You are not always responding to reality.",
        "doorway_url": "https://geralddaquila.com/arc-vii/",
    }
    finalized = apply_terminal_response_contract(QUESTION, payload)
    assert finalized["cultural_symbol_interpretation_gate"]["recovery_validated"] is True
    assert finalized["doorway_title"] == ""
    assert finalized["doorway_url"] == ""
    assert finalized["doorway_decision"] == "omit"
    assert evaluate_cultural_symbol_interpretation_response(
        QUESTION, finalized["response"]
    )["passed"] is True
