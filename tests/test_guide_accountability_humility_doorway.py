"""Structural regression coverage for the accountability-humility doorway family."""

import json
from pathlib import Path

import main

QUESTION = "How can accountability and humility reinforce each other?"
EXPECTED_TITLE = "The Difference Between Power and Responsibility"
EXPECTED_URL = "https://geralddaquila.com/2026/11/30/the-difference-between-power-and-responsibility/"


def test_exact_question_and_reciprocal_paraphrases_select_the_reviewed_family():
    questions = (
        QUESTION,
        "In what ways do humility and accountability strengthen one another?",
        "How do accountability and humility support each other in practice?",
        "What is the relationship between humility and accountability?",
    )
    for question in questions:
        assert main._select_verified_doorway_conceptual_family(question) == "accountability_humility"


def test_generic_or_adjacent_questions_do_not_capture_the_new_family():
    questions = (
        "What is accountability?",
        "What does humility mean?",
        "What is the relationship between humility and spiritual maturity?",
        "How should a community design decentralized governance?",
        "What is the difference between accountability and humility?",
    )
    for question in questions:
        assert main._select_verified_doorway_conceptual_family(question) != "accountability_humility", question


def test_family_has_the_published_content_inspected_doorway():
    doorway = main._VERIFIED_CONCEPTUAL_FAMILY_DOORWAYS["accountability_humility"]
    assert doorway["title"] == EXPECTED_TITLE
    assert doorway["url"] == EXPECTED_URL
    assert "accountability" in doorway["rationale"].casefold()
    assert "humility" in doorway["rationale"].casefold()
    assert "feedback" in doorway["rationale"].casefold()


def test_terminal_restore_replaces_unrelated_doorway_without_mutating_answer(monkeypatch):
    monkeypatch.setattr(main, "_final_exact_gold_standard_authority", lambda _query: None)
    original_response = (
        "Accountability and humility reinforce each other through feedback, "
        "self-reflection, and responsible follow-through."
    )
    stale = {
        "response": original_response,
        "recommendation": {
            "title": "Centralization vs Decentralization",
            "url": "",
            "rationale": "An unrelated governance continuation.",
        },
        "canonical_doorway": {
            "title": "Centralization vs Decentralization",
            "url": "https://geralddaquila.com/2026/11/16/centralization-vs-decentralization/",
            "rationale": "An unrelated governance continuation.",
        },
        "doorway_selection_status": "VERIFIED_RELEVANT_DESTINATION",
        "doorway_selection_evaluated": True,
        "doorway_selection_source": "final_authoritative_recommendation_contract",
    }

    result = main._guide_restore_verified_doorway(stale, QUESTION)

    assert result["response"] == original_response
    assert result["recommendation"]["title"] == EXPECTED_TITLE
    assert result["recommendation"]["url"] == EXPECTED_URL
    assert result["canonical_doorway"] == result["recommendation"]
    assert result["authoritative_doorway"] == result["recommendation"]
    assert result["doorway_selection_status"] == "VERIFIED_RELEVANT_DESTINATION"
    assert result["doorway_selection_source"] == "reviewed_accountability_humility_family"


def test_near_miss_is_immutable_and_candidate_is_not_prematurely_registered():
    root = Path(__file__).resolve().parent
    near_miss = json.loads(
        (root / "fixtures/general-guide-accountability-humility-nearmiss-2026-12-03.json")
        .read_text(encoding="utf-8")
    )
    candidate = json.loads(
        (root / "fixtures/general-guide-accountability-humility-reciprocal-reinforcement-candidate-2026-12-03.json")
        .read_text(encoding="utf-8")
    )

    assert near_miss["status"] == "NEAR_MISS"
    assert near_miss["gold_star_approved"] is False
    assert near_miss["observed_doorway_title"] == "Centralization vs Decentralization"
    assert near_miss["observed_response_verbatim"] is None
    assert near_miss["observed_response_capture"]["sha256"] == (
        "81556f0c005b1bd0bbf070e2e7768c5d72f92170bad21fca4e9a4cc61d64b8dd"
    )
    assert candidate["status"] == "GOLD_STAR_APPROVED_STANDALONE_EXEMPLAR"
    assert candidate["expected_doorway"]["title"] == EXPECTED_TITLE
    assert candidate["expected_doorway"]["url"] == EXPECTED_URL
    assert candidate["expected_response"] == (
        "Accountability and humility reinforce each other because each one makes the other possible and sustainable. "
        "Accountability without humility easily becomes blame, defensiveness, or performance—people admit fault only "
        "to protect their image, not to change. Humility without accountability easily becomes passive self-criticism "
        "or vague good intentions that never reach behavior.\\n\\n"
        "Together they form a loop: humility lets a person see their own part in a problem without collapsing into shame, "
        "and accountability turns that insight into repair, changed behavior, and restored trust. Each success in owning "
        "a mistake deepens humility, and each act of honest self-appraisal makes future accountability easier. The "
        "relationship is not about endless self-condemnation: it is about clear-eyed responsibility paired with the "
        "willingness to learn and make amends."
    )
    assert candidate["user_reviewed_response"] is True
    assert candidate["explicit_user_elevation_approval"] is True
    assert candidate["rating_out_of_10"] == 9.3
    assert candidate["freeze_policy"] == "immutable_exact_screenshot_answer_and_verified_doorway_pair"
    assert candidate["provenance"]["screenshot_sha256"] == (
        "68b84a45f6e2213da090bc1ec37a1880fc162080c76fdede3950bb8e118a2aff"
    )
    assert candidate["runtime_transfer"] is False
    assert candidate["gold_star_capabilities"]["exact_answer_authority"] is False
    assert candidate["gold_star_capabilities"]["deterministic_fallback_eligible"] is False
