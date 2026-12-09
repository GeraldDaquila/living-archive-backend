from gold_star_canonical_semantic_answer_authority import (
    _eligible,
    _current_quality_admitted,
    resolve_canonical_gold_star_answer,
)

QUERY = "How can a person develop discernment under conditions of overload?"
RESPONSE = "Historical answer must not be served as current Gold Star."


def record(status="USER_APPROVED_GOLD_STANDARD", quality=None):
    item = {
        "benchmark_id": "general-guide-discernment-under-overload-2026-12-08",
        "status": status,
        "query": QUERY,
        "expected_response": RESPONSE,
        "gold_star_capabilities": {"exact_answer_authority": True},
    }
    if quality is not None:
        item["quality_adjudication"] = quality
    return item


def test_revoked_quality_record_is_not_current_answer_authority():
    candidate = record("QUALITY_REVOKED_PENDING_REBUILD", {
        "status": "FAIL_GOLD_STAR_QUALITY_REVIEW",
        "rubric_version": "GOLD_STAR_ADAPTIVE_INTELLIGENCE_STANDARD_V2",
        "reviewed_by": "independent_quality_review",
    })
    assert _current_quality_admitted(candidate) is False
    assert _eligible(candidate) is False
    assert resolve_canonical_gold_star_answer(QUERY, {"candidate": candidate}) is None


def test_failed_quality_disposition_blocks_even_if_registry_status_says_approved():
    candidate = record(quality={
        "status": "FAIL_GOLD_STAR_QUALITY_REVIEW",
        "rubric_version": "GOLD_STAR_ADAPTIVE_INTELLIGENCE_STANDARD_V2",
        "reviewed_by": "independent_quality_review",
    })
    assert _eligible(candidate) is False
    assert resolve_canonical_gold_star_answer(QUERY, {"candidate": candidate}) is None


def test_pending_or_malformed_quality_review_fails_closed():
    for quality in (
        {"status": "QUALITY_REVIEW_PENDING"},
        {"status": "PASS_GOLD_STAR_QUALITY_REVIEW", "rubric_version": "wrong", "reviewed_by": "independent_quality_review"},
        "not-a-review",
    ):
        candidate = record(quality=quality)
        assert _eligible(candidate) is False
        assert resolve_canonical_gold_star_answer(QUERY, {"candidate": candidate}) is None


def test_unapproved_candidate_never_becomes_answer_authority():
    candidate = record("CANDIDATE_PENDING_USER_REVIEW", {
        "status": "PASS_GOLD_STAR_QUALITY_REVIEW",
        "rubric_version": "GOLD_STAR_ADAPTIVE_INTELLIGENCE_STANDARD_V2",
        "reviewed_by": "independent_quality_review",
    })
    assert _eligible(candidate) is False
    assert resolve_canonical_gold_star_answer(QUERY, {"candidate": candidate}) is None


def test_current_independently_passed_quality_record_can_be_exactly_served():
    candidate = record(quality={
        "status": "PASS_GOLD_STAR_QUALITY_REVIEW",
        "rubric_version": "GOLD_STAR_ADAPTIVE_INTELLIGENCE_STANDARD_V2",
        "reviewed_by": "independent_quality_review",
    })
    assert _current_quality_admitted(candidate) is True
    assert _eligible(candidate) is True


def test_legacy_approved_record_without_v2_adjudication_remains_migratable():
    # Existing registry records predate v2 adjudication; preserve backward
    # compatibility only for already-approved status, never for candidates.
    assert _eligible(record()) is True
