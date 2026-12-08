

def test_runtime_standards_preserve_canonical_query_for_semantic_authority():
    # Regression: loader records historically omitted their source question,
    # causing _eligible() to reject every semantic candidate silently.
    from general_guide_gold_standards import load_approved_standards

    standards = load_approved_standards()
    record = standards.get("what is the relationship between agency and circumstance?")
    assert record is not None
    assert record["query"] == "What is the relationship between agency and circumstance?"
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["gold_star_capabilities"]["exact_answer_authority"] is True
