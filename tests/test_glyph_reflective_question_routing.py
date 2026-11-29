"""Regression tests for explicit Glyph lookup versus reflective Guide questions."""
import main


REFLECTIVE_PROJECTION_QUESTION = (
    "Where might I be projecting a personal need onto a symbol, archetype, "
    "or metaphysical framework?"
)


def test_reflective_symbol_question_stays_with_the_guide():
    assert not main._is_glyph_finder_request(REFLECTIVE_PROJECTION_QUESTION)
    route = main._guide_route_fallback(REFLECTIVE_PROJECTION_QUESTION)
    assert route["route"] != "glyph"


def test_other_reflective_symbol_questions_do_not_trigger_glyph_handoff():
    queries = (
        "What does my attraction to this symbol reveal about my unmet needs?",
        "How might an archetype help me understand a recurring personal pattern?",
        "Where am I using a metaphysical framework to avoid an uncomfortable feeling?",
        "What personal meaning am I assigning to this icon?",
    )
    for query in queries:
        assert not main._is_glyph_finder_request(query)


def test_explicit_symbol_lookup_still_uses_the_native_glyph_finder():
    queries = (
        "What is this symbol?",
        "What does this icon mean?",
        "Find the mark for sovereignty",
        "Show me a symbol for reciprocity",
        "Where can I find the symbol for stewardship?",
        "Where is the mark for sovereignty?",
    )
    for query in queries:
        assert main._is_glyph_finder_request(query)


def test_explicit_glyph_search_still_uses_the_native_finder():
    queries = (
        "Find Glyphs for sovereignty",
        "Show me Guardian Glyphs related to reciprocity",
    )
    for query in queries:
        assert main._is_glyph_finder_request(query)


def test_deterministic_fallback_uses_the_same_glyph_intent_boundary():
    route = main._guide_route_fallback(REFLECTIVE_PROJECTION_QUESTION)
    assert route["route"] != "glyph"


def test_round_one_route_prompt_distinguishes_symbol_subject_from_lookup_intent():
    assert "a symbol mentioned inside a reflective or interpretive question is not lookup intent" in main._GUIDE_ROUTE_PROMPT
    assert "Never choose glyph solely because a question contains" in main._GUIDE_ROUTE_PROMPT
