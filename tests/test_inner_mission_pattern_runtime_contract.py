from pathlib import Path

from inner_mission_pattern_contract import (
    build_inner_mission_pattern_instruction,
    build_inner_mission_pattern_recovery,
    evaluate_inner_mission_pattern_response,
    is_inner_mission_pattern_question,
)

QUESTION = "What inner 'memory', calling, or symbolic pattern keeps returning across different chapters of my life?"


def test_question_classifier_is_narrow_and_relevant():
    assert is_inner_mission_pattern_question(QUESTION)
    assert not is_inner_mission_pattern_question("What is the Inner Mission Spiral?")
    assert not is_inner_mission_pattern_question("How do I build a daily habit?")


def test_question_scoped_instruction_sets_epistemic_and_agency_boundaries():
    instruction = build_inner_mission_pattern_instruction(QUESTION).casefold()
    assert "observation, not" in instruction
    assert "never diagnose" in instruction
    assert "ordinary alternatives" in instruction
    assert "counterexamples" in instruction
    assert "major decisions" in instruction
    assert build_inner_mission_pattern_instruction("What is a recurring habit?") == ""


def test_deterministic_recovery_passes_all_response_obligations():
    answer = build_inner_mission_pattern_recovery()
    report = evaluate_inner_mission_pattern_response(QUESTION, answer)
    assert report["applies"] is True
    assert report["passed"] is True, report["missing"]


def test_unqualified_causal_and_pathologizing_answer_fails():
    answer = (
        "Recurring patterns usually mean your psyche is signaling an unresolved core need "
        "and an unhealed internal void. Projection and awakening explain the pattern."
    )
    report = evaluate_inner_mission_pattern_response(QUESTION, answer)
    assert report["applies"] is True
    assert report["passed"] is False
    assert "no_unfounded_diagnosis" in report["missing"]
    assert "alternative_explanations" in report["missing"]


def test_runtime_composition_and_terminal_gate_are_wired():
    source = Path(__file__).resolve().parents[1].joinpath("general_guide_composition.py").read_text(encoding="utf-8")
    assert "build_inner_mission_pattern_instruction" in source
    assert "evaluate_inner_mission_pattern_response" in source
    assert "build_inner_mission_pattern_recovery" in source
    assert "inner_mission_pattern_gate" in source


def test_original_near_miss_fixture_remains_immutable():
    import json
    fixture = Path(__file__).resolve().parent / "fixtures" / "general-guide-inner-mission-pattern-response-candidate-2026-12-02.json"
    data = json.loads(fixture.read_text(encoding="utf-8"))
    assert data["immutable_near_miss"]["status"] == "IMMUTABLE_NEAR_MISS"
    assert "unhealed internal void" in data["immutable_near_miss"]["response"]
