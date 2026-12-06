"""Gate 3 contract tests for provider-independent visitor failure recovery content."""

from visitor_failure_recovery import compose_visitor_failure_recovery


def test_transformation_rebranding_recovery_discloses_no_archive_source_claim():
    result = compose_visitor_failure_recovery(
        "How can we tell transformation from rebranding?"
    )

    assert result["response"]
    assert "decision rights" in result["response"]
    assert "durable" in result["response"]
    assert "no Living Archive source attribution is claimed" in result["basis_explanation"]
    assert "canonical retrieval were unavailable" in result["basis_explanation"]


def test_unmatched_query_returns_explicit_service_limited_non_answer():
    result = compose_visitor_failure_recovery(
        "What happened in the exact local meeting yesterday?"
    )

    assert result["response"]
    assert "couldn't complete the full answer" in result["response"]
    assert "not a substantive answer" in result["response"]
    assert "no substantive answer or Living Archive attribution is claimed" in (
        result["basis_explanation"]
    )


def test_whitespace_and_case_normalization_retain_intended_recovery_class():
    result = compose_visitor_failure_recovery(
        "  TRANSFORMATION   from\n REBRANDING? "
    )

    assert "Transformation becomes mere rebranding" in result["response"]
    assert "provider-independent conceptual orientation" in result["basis_explanation"]


def test_recovery_content_is_nonempty_and_bounded():
    for query in ("", "ordinary query", "transformation and rebranding"):
        result = compose_visitor_failure_recovery(query)
        assert isinstance(result, dict)
        assert result["response"].strip()
        assert result["basis_explanation"].strip()
        assert len(result["response"]) <= 2000
        assert len(result["basis_explanation"]) <= 1000
