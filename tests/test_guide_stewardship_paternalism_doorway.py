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
