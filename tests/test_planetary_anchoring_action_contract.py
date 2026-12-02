"""Focused runtime and regression tests for planetary-anchoring situated action."""
import json
from pathlib import Path

import general_guide_composition as composition
from planetary_anchoring_action_contract import (
    build_planetary_anchoring_action_instruction,
    build_planetary_anchoring_action_recovery,
    evaluate_planetary_anchoring_action_response,
    is_planetary_anchoring_action_question,
)

ROOT = Path(__file__).resolve().parents[1]
QUESTION = (
    "If planetary anchoring is understood symbolically or literally, "
    "what local, embodied action expresses that orientation today?"
)
FIXTURE = ROOT / "tests/fixtures/general-guide-planetary-anchoring-local-action-nearmiss-2026-12-02.json"


def test_classifier_is_narrow():
    assert is_planetary_anchoring_action_question(QUESTION)
    assert not is_planetary_anchoring_action_question("What is planetary anchoring?")
    assert not is_planetary_anchoring_action_question("What local action can reduce household waste?")


def test_instruction_preserves_interpretive_and_scientific_boundaries():
    instruction = build_planetary_anchoring_action_instruction(QUESTION).casefold()
    for phrase in ("symbolic and literal", "do not assume bare feet", "quantum entanglement",
                   "one act measurably changes planetary conditions", "situated action"):
        assert phrase in instruction
    assert build_planetary_anchoring_action_instruction("What is a garden?") == ""


def test_deterministic_recovery_passes_all_obligations():
    answer = build_planetary_anchoring_action_recovery()
    report = evaluate_planetary_anchoring_action_response(QUESTION, answer)
    assert report["applies"] is True
    assert report["passed"] is True, report["missing"]


def test_barefoot_universal_and_quantum_proof_claims_fail():
    weak = (
        "Begin by standing barefoot on natural earth. Quantum entanglement proves "
        "we are all connected. Planting a seed will stabilize the planet."
    )
    report = evaluate_planetary_anchoring_action_response(QUESTION, weak)
    assert report["applies"] is True
    assert report["passed"] is False
    assert "symbolic_and_literal_distinction" in report["missing"]
    assert "does_not_assume_barefoot_or_land_access" in report["missing"]
    assert "science_boundary" in report["missing"]
    assert "scale_and_limits" in report["missing"]


def test_runtime_instruction_and_both_enforcement_boundaries_are_wired():
    source = (ROOT / "general_guide_composition.py").read_text(encoding="utf-8")
    assert "build_planetary_anchoring_action_instruction" in source
    assert "evaluate_planetary_anchoring_action_response" in source
    assert "build_planetary_anchoring_action_recovery" in source
    assert "planetary_anchoring_action_gate" in source


def test_original_near_miss_fixture_is_unchanged_and_not_promoted():
    record = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert record["status"] == "IMMUTABLE_NEAR_MISS"
    assert record["screenshot_sha256"] == "2c78fd86ea7613d074b5162255ee1e63de21a075605adb468f42064b2ad08ff1"
    assert "Begin by standing barefoot on natural earth" in record["response"]
    assert record["visible_doorway"] is None


def test_final_runtime_contract_recovers_deficient_provider_prose():
    repaired = composition.enforce_response_contracts(
        QUESTION,
        "Begin by standing barefoot on natural earth. Quantum entanglement proves unity.",
    )
    assert evaluate_planetary_anchoring_action_response(QUESTION, repaired)["passed"] is True


def test_terminal_payload_contract_recovers_deficient_visitor_answer():
    payload = {"response": "Begin by standing barefoot on natural earth. Quantum entanglement proves unity."}
    repaired = composition.apply_terminal_response_contract(QUESTION, payload)
    assert evaluate_planetary_anchoring_action_response(QUESTION, repaired["response"])["passed"] is True
    assert repaired["planetary_anchoring_action_gate"]["status"] == "deterministic_recovery_applied"
