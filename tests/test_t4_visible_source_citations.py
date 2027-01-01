from pathlib import Path

from t4_visible_source_citations import append_verified_source_citations


def test_verified_t4_sources_are_rendered_as_visible_markdown_links():
    answer = "Compare the source hierarchy without inventing a reconciliation."
    basis = {"kind": "archive_supported"}
    references = [
        {
            "source_type": "canonical_archive",
            "title": "Constitutional Retrieval Protocol",
            "url": "https://geralddaquila.com/constitutional-retrieval-protocol/",
        },
        {
            "source_type": "canonical_archive",
            "title": "Living Archive Constitutional Register",
            "url": "https://geralddaquila.com/living-archive-constitutional-register/",
        },
    ]

    result = append_verified_source_citations(answer, basis, references)

    assert result.startswith(answer + "\n\n**Sources**")
    assert "[Constitutional Retrieval Protocol](https://geralddaquila.com/constitutional-retrieval-protocol/)" in result
    assert "[Living Archive Constitutional Register](https://geralddaquila.com/living-archive-constitutional-register/)" in result


def test_citation_renderer_does_not_upgrade_method_or_general_answers():
    answer = "A bounded method explanation."
    references = [{
        "source_type": "canonical_archive",
        "title": "Constitutional Retrieval Protocol",
        "url": "https://geralddaquila.com/constitutional-retrieval-protocol/",
    }]

    assert append_verified_source_citations(answer, {"kind": "method_explanation"}, references) == answer
    assert append_verified_source_citations(answer, {"kind": "general_knowledge"}, references) == answer


def test_citation_renderer_rejects_unverified_or_noncanonical_references():
    answer = "A source-grounded method explanation."
    basis = {"kind": "archive_supported"}
    references = [
        {"source_type": "canonical_archive", "title": "External", "url": "https://example.org/source"},
        {"source_type": "canonical_archive", "title": "HTTP", "url": "http://geralddaquila.com/source"},
        {"source_type": "approved_reference_contract", "title": "Approved", "url": "https://geralddaquila.com/source"},
        {"source_type": "canonical_archive", "title": "Bad host", "url": "https://geralddaquila.com.evil.test/source"},
    ]

    assert append_verified_source_citations(answer, basis, references) == answer


def test_archive_supported_answers_render_citations_at_shared_visitor_boundary():
    source = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")
    assert "append_verified_source_citations as _append_t4_visible_source_citations" in source
    assert "_append_t4_visible_source_citations(" in source
    # Citation rendering must not be restricted to the T4 precedence prompt:
    # other archive-supported calibration answers must expose their verified
    # sources too, while the renderer itself keeps the evidence gate fail-closed.
    assert "if _is_t4_source_precedence_question(query):" not in source[
        source.index("_build_gold_star_evidence_assessment("):
        source.index("payload = {", source.index("_build_gold_star_evidence_assessment("))
    ]


def test_multiple_verified_archive_sources_are_rendered_for_non_t4_queries():
    answer = "A bounded community application grounded in retrieved Archive material."
    basis = {"kind": "archive_supported"}
    references = [
        {
            "source_type": "canonical_archive",
            "title": "Living Archive Constitutional Register",
            "url": "https://geralddaquila.com/living-archive-constitutional-register/",
        },
        {
            "source_type": "canonical_archive",
            "title": "Applied Stewardship Field Guides",
            "url": "https://geralddaquila.com/applied-stewardship/",
        },
        {
            "source_type": "canonical_archive",
            "title": "Constitutional Retrieval Protocol",
            "url": "https://geralddaquila.com/constitutional-retrieval-protocol/",
        },
    ]

    result = append_verified_source_citations(answer, basis, references)

    assert result.startswith(answer + "\n\n**Sources**")
    assert result.count("](https://geralddaquila.com/") == 3


def test_final_delivery_citation_renderer_is_idempotent():
    answer = "Compare the two sources."
    basis = {"kind": "archive_supported"}
    references = [{
        "source_type": "canonical_archive",
        "title": "Constitutional Retrieval Protocol",
        "url": "https://geralddaquila.com/constitutional-retrieval-protocol/",
    }]
    once = append_verified_source_citations(answer, basis, references)
    twice = append_verified_source_citations(once, basis, references)
    assert twice == once


def test_leading_emoji_decoration_is_removed_from_inline_source_titles():
    answer = "A source-grounded answer."
    basis = {"kind": "archive_supported"}
    references = [
        {
            "source_type": "canonical_archive",
            "title": "📚 Sovereignty",
            "url": "https://geralddaquila.com/sovereignty/",
        },
        {
            "source_type": "canonical_archive",
            "title": "🌱 Applied Stewardship Field Guides",
            "url": "https://geralddaquila.com/applied-stewardship/",
        },
        {
            "source_type": "canonical_archive",
            "title": "Constitutional Architecture",
            "url": "https://geralddaquila.com/constitutional-architecture/",
        },
    ]

    result = append_verified_source_citations(answer, basis, references)

    assert "- [Sovereignty](https://geralddaquila.com/sovereignty/)" in result
    assert "- [Applied Stewardship Field Guides](https://geralddaquila.com/applied-stewardship/)" in result
    assert "- [Constitutional Architecture](https://geralddaquila.com/constitutional-architecture/)" in result
    assert "📚" not in result
    assert "🌱" not in result


def test_emoji_inside_a_canonical_title_is_not_removed():
    answer = "A source-grounded answer."
    basis = {"kind": "archive_supported"}
    references = [{
        "source_type": "canonical_archive",
        "title": "A title with 📚 context",
        "url": "https://geralddaquila.com/source/",
    }]

    result = append_verified_source_citations(answer, basis, references)

    assert "[A title with 📚 context](https://geralddaquila.com/source/)" in result
