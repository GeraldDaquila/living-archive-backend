import main


QUESTION = "Can stewardship become paternalistic? What safeguards are needed?"
EXPECTED_TITLE = "What Is Overflow? Reframing Abundance Beyond Wealth Accumulation"
EXPECTED_URL = "https://geralddaquila.com/2026/05/31/what-is-overflow-reframing-abundance-beyond-wealth-accumulation/"


def test_stewardship_paternalism_question_selects_its_direct_conceptual_family():
    assert main._select_verified_doorway_conceptual_family(QUESTION) == (
        "stewardship_paternalism_safeguards"
    )


def test_stewardship_paternalism_question_gets_verified_overflow_doorway():
    expected = main._VERIFIED_CONCEPTUAL_FAMILY_DOORWAYS[
        "stewardship_paternalism_safeguards"
    ]
    assert expected["title"] == EXPECTED_TITLE
    assert expected["url"] == EXPECTED_URL
    assert expected["rationale"]
    selected = main._select_guide_node_fallback_doorway(QUESTION)
    assert selected == expected


def test_terminal_restoration_replaces_stale_generic_doorway_without_mutating_frozen_answer():
    # This reproduces the production regression: a broad fallback has already
    # been marked verified before the terminal family restoration executes.
    frozen_response = (
        "Stewardship can become paternalistic when care turns into control.\\n"
        "Safeguards include participation, transparency, grievance mechanisms, "
        "distributed authority, independent oversight, periodic review, capacity "
        "building, and ethical frameworks."
    )
    stale = {
        "response": frozen_response,
        "answer": frozen_response,
        "recommendation": {
            "title": "Standard Inventory — The ‘Sovereign Kit’",
            "url": "https://geralddaquila.com/standard-inventory/",
            "rationale": "A broad inventory resource.",
        },
        "canonical_doorway": {
            "title": "Standard Inventory — The ‘Sovereign Kit’",
            "url": "https://geralddaquila.com/standard-inventory/",
            "rationale": "A broad inventory resource.",
        },
        "doorway_selection_status": "VERIFIED_RELEVANT_DESTINATION",
        "doorway_selection_evaluated": True,
        "doorway_selection_source": "final_authoritative_recommendation_contract",
    }

    restored = main._guide_restore_verified_doorway(stale, QUESTION)
    expected = main._VERIFIED_CONCEPTUAL_FAMILY_DOORWAYS[
        "stewardship_paternalism_safeguards"
    ]

    assert restored["response"] == frozen_response
    assert restored["answer"] == frozen_response
    assert restored["recommendation"] == expected
    assert restored["canonical_doorway"] == expected
    assert restored["authoritative_doorway"] == expected
    assert restored["doorway_title"] == EXPECTED_TITLE
    assert restored["doorway_url"] == EXPECTED_URL
    assert restored["doorway_selection_source"] == (
        "reviewed_stewardship_paternalism_family"
    )


def test_related_stewardship_questions_keep_their_existing_doorway_families():
    assert main._select_verified_doorway_conceptual_family(
        "What is the relationship between stewardship and consent?"
    ) == "stewardship_consent_relational_legitimacy"
    assert main._select_verified_doorway_conceptual_family(
        "Why does stewardship matter?"
    ) == "stewardship_significance"


def test_paternalism_without_stewardship_does_not_trigger_this_doorway():
    assert main._select_verified_doorway_conceptual_family(
        "Can a family become paternalistic?"
    ) != "stewardship_paternalism_safeguards"
