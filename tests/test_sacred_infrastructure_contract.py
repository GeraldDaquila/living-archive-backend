import json
from pathlib import Path

import general_guide_composition as composition
from sacred_infrastructure_contract import (
    build_sacred_infrastructure_instruction,
    build_sacred_infrastructure_recovery,
    evaluate_sacred_infrastructure_response,
    is_sacred_infrastructure_question,
)

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = json.loads(
    (ROOT / "tests" / "fixtures" / "general-guide-sacred-infrastructure-four-forms-nearmiss-2026-11-29.json")
    .read_text(encoding="utf-8")
)
QUESTION = FIXTURE["question"]


def test_near_miss_is_preserved_and_narrowly_recognized():
    assert FIXTURE["status"] == "IMMUTABLE_NEAR_MISS"
    assert FIXTURE["response"].endswith("four main")
    assert is_sacred_infrastructure_question(QUESTION)
    assert not is_sacred_infrastructure_question("What infrastructure does a city need?")
    assert not is_sacred_infrastructure_question("What is sacred infrastructure?")


def test_recovery_covers_all_four_lenses_and_consent_boundary():
    report = evaluate_sacred_infrastructure_response(
        QUESTION, build_sacred_infrastructure_recovery()
    )
    assert report["applies"] is True
    assert report["passed"] is True
    assert report["missing"] == []


def test_terminal_boundary_repairs_incomplete_answer_and_synchronizes_aliases():
    payload = {
        "response": FIXTURE["response"],
        "answer": FIXTURE["response"],
        "recommendation": None,
    }
    result = composition.apply_terminal_response_contract(QUESTION, payload)
    assert result is not payload
    assert result["response"] == build_sacred_infrastructure_recovery()
    assert result["answer"] == result["response"]
    assert result["sacred_infrastructure_gate"]["status"] == "deterministic_recovery_applied"
    assert result["sacred_infrastructure_gate"]["recovery_validated"] is True


def test_complete_provider_answer_is_preserved():
    answer = build_sacred_infrastructure_recovery()
    payload = {"response": answer, "answer": answer}
    result = composition.apply_terminal_response_contract(QUESTION, payload)
    assert result["response"] == answer
    assert "sacred_infrastructure_gate" not in result


def test_instruction_is_question_scoped():
    assert "not as a canonical four-part" in build_sacred_infrastructure_instruction(QUESTION)
    assert build_sacred_infrastructure_instruction("How do city infrastructure systems work?") == ""


def test_unrelated_question_is_not_rewritten():
    payload = {"response": "A city relies on roads, water, energy, and public services."}
    result = composition.apply_terminal_response_contract(
        "What infrastructure does a city need?", payload
    )
    assert result is payload
