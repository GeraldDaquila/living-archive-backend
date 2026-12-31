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


def test_main_wires_citations_only_after_t4_evidence_assessment():
    source = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")
    assert "append_verified_source_citations as _append_t4_visible_source_citations" in source
    assert "if _is_t4_source_precedence_question(query):" in source
    assert "_append_t4_visible_source_citations(" in source
