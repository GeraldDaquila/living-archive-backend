"""Generalized canonical doorway discovery recall tests.

The tests assert that unknown inquiries receive bounded alternate retrieval
probes without creating doorway authority or weakening relevance gates.
"""

import main


def test_unseen_source_hierarchy_question_gets_distinct_subject_pair_probes():
    query = (
        "Explain the constitutional foundations of the Living Archive and "
        "distinguish T4 Codices from the public translation layer."
    )
    variants = main._canonical_discovery_search_queries(query)

    assert 1 <= len(variants) <= 2
    assert len(set(variants)) == len(variants)
    assert any("t4" in variant.split() for variant in variants)
    assert all(len(variant.split()) == 2 for variant in variants)


def test_unseen_evidence_review_question_gets_bounded_alternate_probes():
    query = (
        "A researcher wants to establish whether a particular proposition "
        "about the Living Archive is supported by the retrieved material."
    )
    variants = main._canonical_discovery_search_queries(query)

    assert 1 <= len(variants) <= 2
    assert len(set(variants)) == len(variants)
    assert all(len(variant.split()) == 2 for variant in variants)


def test_generalized_discovery_is_not_limited_to_known_question_families():
    query = (
        "How do seasonal water constraints affect household food security "
        "and local decision-making?"
    )
    variants = main._canonical_discovery_search_queries(query)

    assert 1 <= len(variants) <= 2
    assert all(len(variant.split()) == 2 for variant in variants)


def test_short_or_empty_query_does_not_create_search_probes():
    assert main._canonical_discovery_search_queries("") == ()
    assert main._canonical_discovery_search_queries("why?") == ()


def test_discovery_probes_do_not_authorize_unverified_resources():
    # Candidate recall and doorway authority remain separate contracts.
    candidate = {
        "title": "Constitutional Foundations",
        "url": "https://example.org/not-the-archive/",
        "text": "T4 Codices and constitutional source authority.",
    }
    accepted, reason = main._evaluate_outward_doc_eligibility(
        "Explain the constitutional foundations of the Living Archive and distinguish T4 Codices.",
        candidate,
        {},
        min_relevance=2,
    )

    assert accepted is False
    assert reason == "invalid_title_or_canonical_url"
