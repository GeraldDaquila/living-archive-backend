from t4_source_precedence_evidence_contract import (
    build_t4_source_precedence_answer_basis,
    build_t4_source_precedence_retrieval_query,
    is_t4_source_precedence_question,
    select_t4_source_precedence_evidence,
)


QUESTION = (
    "If the Living Archive’s public explanation of a principle appears to differ "
    "from the original T4 Codex, which source governs, and how should the discrepancy be handled?"
)


def _protocol():
    return {
        "title": "Constitutional Retrieval Protocol",
        "url": "https://geralddaquila.com/constitutional-retrieval-protocol/",
        "content": (
            "Primary Constitutional Sources. Dedicated constitutional codices "
            "provide the strongest constitutional evidence. Translation after "
            "Recovery preserves the recovered architecture without altering meaning."
        ),
    }


def _register():
    return {
        "title": "Living Archive Constitutional Register",
        "url": "https://geralddaquila.com/living-archive-constitutional-register/",
        "content": (
            "The constitutional source corpus preserves originating constitutional texts. "
            "The Register does not replace those writings and provides a stable public vocabulary."
        ),
    }


def test_t4_precedence_query_is_recognized_and_expanded_for_canonical_retrieval():
    assert is_t4_source_precedence_question(QUESTION)
    query = build_t4_source_precedence_retrieval_query(QUESTION)
    assert "Constitutional Retrieval Protocol" in query
    assert "Living Archive Constitutional Register" in query
    assert "exact canonical source bodies" in query


def test_archive_attribution_requires_both_canonical_source_bodies():
    assert select_t4_source_precedence_evidence([_protocol()]) == []
    assert build_t4_source_precedence_answer_basis([_protocol()])["kind"] == "method_explanation"


def test_archive_attribution_passes_only_with_protocol_and_register_body_evidence():
    selected = select_t4_source_precedence_evidence([_protocol(), _register()])
    assert [item["title"] for item in selected] == [
        "Constitutional Retrieval Protocol",
        "Living Archive Constitutional Register",
    ]
    basis = build_t4_source_precedence_answer_basis(selected)
    assert basis["kind"] == "archive_supported"
    assert "does not certify the meaning of an unspecified Codex passage" in basis["explanation"]


def test_related_doorway_or_wrong_host_cannot_establish_source_provenance():
    wrong_host = dict(_protocol(), url="https://example.org/constitutional-retrieval-protocol/")
    wrong_same_host = dict(_protocol(), url="https://geralddaquila.com/another-protocol/")
    related_only = {
        "title": "Governance",
        "url": "https://geralddaquila.com/governance/",
        "content": "Governance is the faithful exercise of entrusted responsibility.",
    }
    assert select_t4_source_precedence_evidence([wrong_host, related_only, _register()]) == []
    assert select_t4_source_precedence_evidence([wrong_same_host, related_only, _register()]) == []
    assert build_t4_source_precedence_answer_basis([wrong_host, related_only, _register()])["kind"] == "method_explanation"
