"""Question-scoped regression tests for bounded Archive revisability."""
import json
from pathlib import Path

import general_guide_composition as guide
from archive_revisability_boundedness_contract import (
    is_archive_revisability_boundedness_question,
    evaluate_archive_revisability_boundedness_response,
    build_archive_revisability_boundedness_recovery,
    build_archive_revisability_boundedness_instruction,
)

QUESTION = "How can the Archive remain revisable without becoming conceptually unbounded?"
FIXTURE = Path(__file__).parent / "fixtures" / "general-guide-archive-revisability-nearmiss-2026-11-30.json"


def test_exact_question_is_recognized_without_capturing_adjacent_queries():
    assert is_archive_revisability_boundedness_question(QUESTION)
    assert not is_archive_revisability_boundedness_question("What is the Living Archive?")
    assert not is_archive_revisability_boundedness_question("How should an archive preserve institutional memory?")
    assert not is_archive_revisability_boundedness_question("Can a constitution be amended?")


def test_original_screenshot_is_preserved_unchanged_as_nearmiss():
    original = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert original["disposition"] == "IMMUTABLE_NEAR_MISS"
    assert original["question"] == QUESTION
    report = evaluate_archive_revisability_boundedness_response(QUESTION, original["response"])
    assert report["applies"] is True
    assert report["passed"] is False
    assert "states_protected_invariants" in report["missing"]
    assert "defines_revision_authority" in report["missing"]
    assert "provides_boundary_test" in report["missing"]


def test_recovery_meets_every_structural_obligation():
    answer = build_archive_revisability_boundedness_recovery()
    report = evaluate_archive_revisability_boundedness_response(QUESTION, answer)
    assert report["passed"] is True
    assert report["missing"] == []
    assert "https://" not in answer
    assert "Spirituality Without Escapism" not in answer
    assert "Continue Exploring" not in answer
    assert "not an ordinary content update" in answer
    assert "does not become canonical until validation" in answer


def test_instruction_is_question_scoped_and_preserves_authority_boundaries():
    instruction = build_archive_revisability_boundedness_instruction(QUESTION)
    assert "constitutional invariants" in instruction
    assert "Do not invent specific officeholders" in instruction
    assert "standard separate Continue Exploring doorway" in instruction
    assert "never paste its title, URL, Markdown link, or HTML anchor" in instruction
    assert build_archive_revisability_boundedness_instruction("What is photosynthesis?") == ""


def test_composition_boundary_recovers_original_nearmiss():
    original = json.loads(FIXTURE.read_text(encoding="utf-8"))
    recovered = guide.enforce_response_contracts(QUESTION, original["response"])
    report = evaluate_archive_revisability_boundedness_response(QUESTION, recovered)
    assert report["passed"] is True


def test_terminal_boundary_recovers_even_if_navigation_is_suppressed():
    original = json.loads(FIXTURE.read_text(encoding="utf-8"))
    payload = {
        "response": original["response"],
        "answer": original["response"],
        "navigation_suppressed_by_task_contract": True,
        "doorway_decision": "omit",
    }
    finalized = guide.apply_terminal_response_contract(QUESTION, payload)
    assert finalized["response"] == finalized["answer"]
    assert evaluate_archive_revisability_boundedness_response(QUESTION, finalized["response"])["passed"] is True
    assert finalized["archive_revisability_boundedness_gate"]["status"] == "deterministic_recovery_applied"


def test_inline_doorway_hyperlink_is_rejected_as_nonstandard_presentation():
    answer = build_archive_revisability_boundedness_recovery()
    linked = answer + (
        "\n\n[Spirituality Without Escapism]"
        "(https://geralddaquila.com/2026/11/10/spirituality-without-escapism-staying-human-during-awakening-narratives/)"
    )
    report = evaluate_archive_revisability_boundedness_response(QUESTION, linked)
    assert report["passed"] is False
    assert "doorway_separated_from_answer" in report["missing"]


def test_terminal_boundary_preserves_separate_doorway_metadata():
    answer = build_archive_revisability_boundedness_recovery()
    doorway_url = (
        "https://geralddaquila.com/2026/11/10/"
        "spirituality-without-escapism-staying-human-during-awakening-narratives/"
    )
    payload = {
        "response": answer,
        "answer": answer,
        "doorway_title": "Spirituality Without Escapism: Staying Human During Awakening Narratives",
        "doorway_url": doorway_url,
        "doorway_decision": "selected",
    }
    finalized = guide.apply_terminal_response_contract(QUESTION, payload)
    assert finalized["response"] == answer
    assert finalized["doorway_title"] == payload["doorway_title"]
    assert finalized["doorway_url"] == doorway_url
    assert "https://" not in finalized["response"]
    assert evaluate_archive_revisability_boundedness_response(
        QUESTION, finalized["response"]
    )["passed"] is True



def test_approved_gold_star_fixture_matches_canonical_registry_and_separate_doorway():
    fixture = json.loads((Path(__file__).parent / "fixtures" / "general-guide-archive-revisability-gold-star-2026-11-30.json").read_text(encoding="utf-8"))
    registry = json.loads((Path(__file__).resolve().parents[1] / "docs/qa/gold_standard_registry.json").read_text(encoding="utf-8"))
    record = next(item for item in registry["records"] if item["benchmark_id"] == fixture["benchmark_id"])
    assert fixture["disposition"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["expected_response"] == fixture["expected_response"]
    assert record["expected_doorway"] == fixture["expected_doorway"]
    assert record["doorway_status"] == "VERIFIED_CANONICAL_DESTINATION"
    assert "https://" not in record["expected_response"]
    assert record["numbering_status"] == "UNASSIGNED"
    assert record["runtime_transfer"] is False
    assert record["gold_star_capabilities"]["standalone_response_quality_exemplar"] is True
    assert record["gold_star_capabilities"]["exact_answer_authority"] is False
    assert record["gold_star_capabilities"]["deterministic_fallback_eligible"] is False
    assert record["gold_star_capabilities"]["active_quality_contributor"] is False
