"""Regression for the contemplative-practice relational-accountability doorway."""

import main


QUERY = (
    "A person's contemplative practice brings relief but is being used to avoid "
    "an urgent conversation about harm. How can the Guide respect the practice "
    "while restoring ethical and relational responsibility?"
)

EXPECTED_TITLE = "Spirituality Without Escapism: Staying Human During Awakening Narratives"
EXPECTED_URL = (
    "https://geralddaquila.com/2026/11/10/"
    "spirituality-without-escapism-staying-human-during-awakening-narratives/"
)


def test_question_selects_the_specific_contemplative_accountability_family():
    assert main._select_verified_doorway_conceptual_family(QUERY) == (
        "contemplative_practice_relational_accountability"
    )


def test_family_doorway_is_verified_and_directly_relevant():
    doorway = main._VERIFIED_CONCEPTUAL_FAMILY_DOORWAYS[
        "contemplative_practice_relational_accountability"
    ]
    assert doorway["title"] == EXPECTED_TITLE
    assert doorway["url"] == EXPECTED_URL
    rationale = doorway["rationale"].casefold()
    assert "relationship problems" in rationale
    assert "personal responsibility" in rationale
    assert "harm and repair" in rationale


def test_terminal_visitor_boundary_replaces_generic_candidate_with_specific_doorway(monkeypatch):
    monkeypatch.setattr(main, "_final_exact_gold_standard_authority", lambda _query: None)
    generic = {
        "title": "Responsibility Without Authority",
        "url": "https://geralddaquila.com/responsibility-without-authority/",
        "rationale": "A broad responsibility resource.",
    }
    payload = {
        "response": "A complete answer that respects the practice and restores accountability.",
        "recommendation": generic,
        "canonical_doorway": generic,
        "doorway_selection_status": "VERIFIED_RELEVANT_DESTINATION",
        "doorway_selection_evaluated": True,
        "doorway_selection_source": "final_authoritative_recommendation_contract",
    }

    result = main._guide_restore_verified_doorway(payload, QUERY)

    assert result["recommendation"]["title"] == EXPECTED_TITLE
    assert result["recommendation"]["url"] == EXPECTED_URL
    assert result["canonical_doorway"] == result["recommendation"]
    assert result["authoritative_doorway"] == result["recommendation"]
    assert result["doorway_selection_status"] == "VERIFIED_RELEVANT_DESTINATION"
    assert result["doorway_selection_source"] == (
        "reviewed_contemplative_relational_accountability_family"
    )


def test_generic_spirituality_or_unrelated_contemplation_does_not_capture_family():
    assert main._select_verified_doorway_conceptual_family(
        "What is the value of meditation for everyday well-being?"
    ) is None
    assert main._select_verified_doorway_conceptual_family(
        "How can a spiritual community improve accountability for charismatic leaders without dismissing spiritual practice itself when oversight is weak?"
    ) == "spiritual_community_accountability"
