from scripts.gold_star_exact_query_contract import normalize_exact_query


def test_normalization_accepts_typographic_and_transport_variants():
    assert normalize_exact_query("  What’s   responsible—governance? ") == (
        "what's responsible-governance"
    )
    assert normalize_exact_query("What is agency?") == normalize_exact_query(
        "WHAT IS AGENCY!!!"
    )


def test_normalization_does_not_make_semantic_or_fuzzy_matches():
    assert normalize_exact_query("What is agency?") != normalize_exact_query(
        "What is the agency?"
    )
    assert normalize_exact_query("How do fear and identity affect judgment?") != (
        normalize_exact_query("How do fear, identity, belonging, and status influence judgment?")
    )
