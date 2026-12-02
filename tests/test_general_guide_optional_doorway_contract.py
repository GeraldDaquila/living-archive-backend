"""Regression contract for optional, value-adding Guide doorways and situated action."""

import json
from pathlib import Path

import general_guide_composition as composition

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/general-guide-planetary-anchoring-local-action-nearmiss-2026-12-02.json"


def test_nearmiss_is_preserved_as_immutable_source_evidence():
    record = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert record["status"] == "IMMUTABLE_NEAR_MISS"
    assert record["question"] == (
        "If planetary anchoring is understood symbolically or literally, "
        "what local, embodied action expresses that orientation today?"
    )
    assert "Begin by standing barefoot on natural earth" in record["response"]
    assert record["visible_doorway"] is None
    assert record["screenshot_sha256"] == (
        "2c78fd86ea7613d074b5162255ee1e63de21a075605adb468f42064b2ad08ff1"
    )


def test_general_guide_doorway_is_optional_not_a_default_engagement_element():
    source = (ROOT / "general_guide_composition.py").read_text(encoding="utf-8")
    forbidden_defaults = (
        "A doorway is a separate but default part",
        "A doorway is a default, separate element",
        "doorway separately by default",
        "Archive doorway by default",
        "include one concise, verified Living Archive doorway",
    )
    for phrase in forbidden_defaults:
        assert phrase not in source
    assert "It is optional, not a default element." in source
    assert "contributes a distinct next step that the completed answer does not already provide" in source
    assert "omit it and let the answer stand on its own" in source


def test_adaptive_intelligence_contract_requires_distinct_value_for_navigation():
    contract = composition._build_question_scoped_adaptive_intelligence_contract(
        "If planetary anchoring is understood symbolically or literally, what local, embodied action expresses that orientation today?"
    )
    assert "offer a concise, verified Living Archive doorway only when it adds a distinct, useful next step" in contract
    assert "A complete answer needs no doorway merely to keep the conversation moving." in contract


def test_local_embodiment_contract_preserves_symbolic_and_literal_readings_and_agency():
    source = composition._GENERAL_GUIDE_SYSTEM
    section = source.split("ABSTRACT ORIENTATION TO LOCAL ACTION (conditional):", 1)[1].split(
        "\n\n", 1
    )[0]
    for phrase in (
        "preserve the distinctions the visitor actually raises",
        "acknowledge both without forcing a choice",
        "different places, abilities, access conditions, and ecological circumstances",
        "do not assume bare feet, private land, soil, mobility",
        "without overstating its planetary impact",
        "A single optional, subject-specific invitation",
        "do not append a generic question",
    ):
        assert phrase in section


def test_optional_local_invitation_does_not_make_answer_dependent_on_personal_disclosure():
    source = composition._GENERAL_GUIDE_SYSTEM
    section = source.split("ABSTRACT ORIENTATION TO LOCAL ACTION (conditional):", 1)[1].split(
        "\n\n", 1
    )[0]
    assert "The answer must be useful without requiring the visitor to disclose personal details." in section
    assert "A separate Archive doorway is warranted only if a verified resource adds a distinct next step" in section
