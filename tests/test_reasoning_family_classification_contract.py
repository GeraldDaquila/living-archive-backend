import json
from pathlib import Path

from reasoning_family_classification_contract import classify_reasoning_challenge

SPEC = {
    "reasoning_operation": "compare",
    "required_inputs": ["question", "family_catalogue"],
    "obligations": ["identify_operation", "test_coverage"],
    "expected_output": "classification",
}
FAMILY = {
    "reasoning_family": "family_a",
    "reasoning_operation": "compare",
    "required_inputs": ["question", "family_catalogue"],
    "invariants": ["identify_operation", "test_coverage"],
    "expected_output": "classification",
    "abstention_boundary": "Do not infer from topic words.",
    "compatible_with": ["family_a", "left", "right"],
}


def test_missing_challenge_spec_abstains():
    assert classify_reasoning_challenge("new topic", None, [FAMILY])["outcome"] == "INSUFFICIENT_INFORMATION"


def test_legacy_catalogue_prose_is_not_promoted_to_structural_taxonomy():
    legacy = {"reasoning_family": "family_a", "transferable_discipline": "Compare things",
              "qualifying_context": "Broad context", "abstention_boundary": "Do not overreach"}
    result = classify_reasoning_challenge("new topic", SPEC, [legacy])
    assert result["outcome"] == "INSUFFICIENT_INFORMATION"
    assert result["reason"] == "catalogue_lacks_structural_descriptors"


def test_one_complete_family_covers_all_obligations():
    result = classify_reasoning_challenge("different subject", SPEC, [FAMILY])
    assert result["outcome"] == "EXISTING_FAMILY"
    assert result["families"] == ["family_a"]


def test_composition_requires_compatible_operation_and_output():
    left = dict(FAMILY, reasoning_family="left", invariants=["identify_operation"], compatible_with=["right"])
    right = dict(FAMILY, reasoning_family="right", invariants=["test_coverage"], compatible_with=["left"])
    result = classify_reasoning_challenge("unfamiliar topic", SPEC, [left, right])
    assert result["outcome"] == "COMPOSITE_FAMILY"
    assert set(result["families"]) == {"left", "right"}


def test_uncovered_obligations_are_only_a_candidate_not_an_approved_family():
    family = dict(FAMILY, invariants=["identify_operation"])
    result = classify_reasoning_challenge("familiar topic", SPEC, [family])
    assert result["outcome"] == "NEW_CHALLENGE_CANDIDATE"
    assert result["covered_obligations"] == ["identify_operation"]
    assert result["uncovered_obligations"] == ["test_coverage"]
    assert result["families"] == ["family_a"]
    assert result["approval_state"] == "NOT_CREATED_NOT_APPROVED"


def test_multiple_full_matches_are_ambiguous_not_arbitrarily_selected():
    other = dict(FAMILY, reasoning_family="family_b", compatible_with=["family_a"])
    result = classify_reasoning_challenge("same operation", SPEC, [FAMILY, other])
    assert result["outcome"] == "AMBIGUOUS"


def test_meta_reasoning_question_receives_structural_classification_guidance():
    from reasoning_family_classification_contract import build_reasoning_family_classification_instruction
    instruction = build_reasoning_family_classification_instruction(
        "How should USE distinguish an existing reasoning family from a genuinely new reasoning challenge?"
    )
    assert "essential reasoning operation" in instruction
    assert "COMPOSITE_FAMILY" in instruction
    assert "NEW_CHALLENGE_CANDIDATE" in instruction
    assert "INCOMPLETE" in instruction.upper()


def test_ordinary_question_does_not_receive_taxonomy_instruction():
    from reasoning_family_classification_contract import build_reasoning_family_classification_instruction
    assert build_reasoning_family_classification_instruction(
        "What is the boiling point of water?"
    ) == ""


def test_composition_is_rejected_without_mutual_compatibility():
    left = dict(FAMILY, reasoning_family="left", invariants=["identify_operation"], compatible_with=[])
    right = dict(FAMILY, reasoning_family="right", invariants=["test_coverage"], compatible_with=[])
    result = classify_reasoning_challenge("topic is not enough", SPEC, [left, right])
    assert result["outcome"] == "AMBIGUOUS"
    assert result["reason"] == "multiple_equally_covering_partial_family_compositions"
    assert result["families"] == [["left"], ["right"]]


def test_composition_beyond_safe_depth_abstains_instead_of_claiming_novelty():
    obligations = [f"obligation_{index}" for index in range(5)]
    catalogue = []
    for index, obligation in enumerate(obligations):
        name = f"family_{index}"
        catalogue.append({
            "reasoning_family": name,
            "reasoning_operation": "compare",
            "required_inputs": ["question", "family_catalogue"],
            "invariants": [obligation],
            "expected_output": "classification",
            "abstention_boundary": "Do not infer from topic words.",
            "compatible_with": [f"family_{other}" for other in range(5) if other != index],
        })
    spec = dict(SPEC, obligations=obligations)
    result = classify_reasoning_challenge("complex challenge", spec, catalogue)
    assert result["outcome"] == "INSUFFICIENT_INFORMATION"
    assert result["reason"] == "potential_composition_exceeds_safe_depth_bound"


def test_reasoning_family_visitor_contract_rejects_generic_nearmiss():
    from reasoning_family_classification_contract import evaluate_reasoning_family_classification_response
    question = "How should USE distinguish between a question that belongs to an existing reasoning family and one that represents a genuinely new reasoning challenge?"
    near_miss = (
        "Start by defining the outcome the change must achieve, the responsibilities that cannot be lost, "
        "and the people who will live with its consequences. Then compare realistic options against those "
        "requirements rather than assuming the proposed course is the only one."
    )
    report = evaluate_reasoning_family_classification_response(question, near_miss)
    assert report["applies"] is True
    assert report["passed"] is False
    assert "reasoning_operation_vs_topic" in report["missing"]
    assert "composite_family" in report["missing"]


def test_reasoning_family_terminal_recovery_passes_full_visitor_contract():
    from reasoning_family_classification_contract import evaluate_reasoning_family_classification_response, build_reasoning_family_classification_recovery
    question = "How should USE distinguish between a question that belongs to an existing reasoning family and one that represents a genuinely new reasoning challenge?"
    report = evaluate_reasoning_family_classification_response(question, build_reasoning_family_classification_recovery())
    assert report["applies"] is True
    assert report["passed"] is True
    assert report["missing"] == []
    recovery = build_reasoning_family_classification_recovery().casefold()
    assert "five possible determinations" in recovery
    assert "four possible determinations" not in recovery


def test_reasoning_family_contract_does_not_apply_to_ordinary_question():
    from reasoning_family_classification_contract import evaluate_reasoning_family_classification_response
    report = evaluate_reasoning_family_classification_response("What is the boiling point of water?", "Water boils at 100 degrees Celsius at sea level.")
    assert report["applies"] is False
    assert report["passed"] is True


def test_user_approved_reasoning_family_gold_star_fixture_passes_and_preserves_nearmiss():
    fixture_path = Path(
        "tests/fixtures/general-guide-reasoning-family-classification-candidate-2026-12-01.json"
    )
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    assert fixture["status"] == "APPROVED_GOLD_STAR_RESPONSE_EXEMPLAR"
    assert fixture["approval"]["user_approved"] is True
    assert fixture["approval"]["gold_star"] is True
    assert fixture["approval"]["registry_admission"] is False
    assert fixture["provenance"]["immutable_near_miss"] == (
        "Issue #2373 preserves the original generic governance response unchanged."
    )
    from reasoning_family_classification_contract import evaluate_reasoning_family_classification_response
    report = evaluate_reasoning_family_classification_response(
        fixture["question"], fixture["response"]
    )
    assert report["passed"], report["missing"]
    assert "five possible determinations" in fixture["response"].casefold()
    assert "four possible determinations" not in fixture["response"].casefold()

def test_provider_exhaustion_uses_task_specific_reasoning_family_recovery():
    from deterministic_answer_recovery import (
        compose_recovery,
        has_registered_recovery,
        registered_recovery_recommendation,
    )
    query = "How should USE distinguish between a question that belongs to an existing reasoning family and one that represents a genuinely new reasoning challenge?"
    answer = compose_recovery(query)
    lower = answer.casefold()
    assert "reasoning operation" in lower
    assert "required inputs" in lower
    assert "obligations" in lower
    assert "expected output" in lower
    assert "existing_family" in lower
    assert "composite_family" in lower
    assert "new_challenge_candidate" in lower
    assert "insufficient_information" in lower
    assert "ambiguous" in lower
    assert "existing family" in lower
    assert "composite family" in lower
    assert "new challenge candidate" in lower
    assert "insufficient information" in lower
    assert "abstain" in lower
    assert "unfamiliar vocabulary" in lower
    assert "qualitative review catalogue" in lower
    assert "Start by defining the outcome the change must achieve" not in answer
    assert has_registered_recovery(query)
    assert registered_recovery_recommendation(query) is None

