from gold_star_canonical_semantic_answer_authority import (
    _eligible,
    _current_quality_admitted,
    resolve_canonical_gold_star_answer,
)
from general_guide_gold_standards import resolve_exact_gold_standard

QUERY = "How can a person develop discernment under conditions of overload?"
RESPONSE = "Historical answer must not be served as current Gold Star."
DIMENSIONS = {
    "prose", "structure", "coherence", "question_fit_and_competence",
    "discernment_and_epistemic_integrity", "resolution_and_practical_utility",
    "continuity_and_developmental_value", "adaptive_learning_integrity",
}


def passed_quality(**overrides):
    quality = {
        "status": "PASS_GOLD_STAR_QUALITY_REVIEW",
        "rubric_version": "GOLD_STAR_ADAPTIVE_INTELLIGENCE_STANDARD_V2",
        "reviewed_by": "independent_quality_review",
        "reviewed_at": "2026-12-09",
        "criterion_level_rationale": "A full independent criterion-level review supports the response quality across all rubric dimensions, task fit, epistemic integrity, resolution, and adaptive-learning discipline.",
        "dimension_scores": {dimension: 4.5 for dimension in DIMENSIONS},
    }
    quality.update(overrides)
    return quality


def record(status="USER_APPROVED_GOLD_STANDARD", quality=None):
    item = {
        # Use an isolated synthetic identity. The real discernment record is
        # canonically revoked and must remain blocked in integration tests.
        "benchmark_id": "test-synthetic-discernment-quality-admission",
        "status": status,
        "query": QUERY,
        "expected_response": RESPONSE,
        "gold_star_capabilities": {"exact_answer_authority": True},
    }
    if quality is not None:
        item["quality_adjudication"] = quality
    return item


def canonical_snapshot(candidate):
    # Unit tests for the admission function must inject their own canonical
    # record. Otherwise the production registry correctly overrides the test
    # fixture when it reuses a real benchmark ID.
    return {candidate["benchmark_id"]: [candidate]}


def test_revoked_quality_record_is_not_current_answer_authority():
    candidate = record("QUALITY_REVOKED_PENDING_REBUILD", {
        "status": "FAIL_GOLD_STAR_QUALITY_REVIEW",
        "rubric_version": "GOLD_STAR_ADAPTIVE_INTELLIGENCE_STANDARD_V2",
        "reviewed_by": "independent_quality_review",
    })
    snapshot = canonical_snapshot(candidate)
    assert _current_quality_admitted(candidate, snapshot) is False
    assert _eligible(candidate, snapshot) is False
    assert resolve_canonical_gold_star_answer(QUERY, {"candidate": candidate}) is None


def test_failed_quality_disposition_blocks_even_if_registry_status_says_approved():
    candidate = record(quality={
        "status": "FAIL_GOLD_STAR_QUALITY_REVIEW",
        "rubric_version": "GOLD_STAR_ADAPTIVE_INTELLIGENCE_STANDARD_V2",
        "reviewed_by": "independent_quality_review",
    })
    snapshot = canonical_snapshot(candidate)
    assert _eligible(candidate, snapshot) is False
    assert resolve_canonical_gold_star_answer(QUERY, {"candidate": candidate}) is None


def test_pending_or_malformed_quality_review_fails_closed():
    for quality in (
        {"status": "QUALITY_REVIEW_PENDING"},
        {"status": "PASS_GOLD_STAR_QUALITY_REVIEW", "rubric_version": "wrong", "reviewed_by": "independent_quality_review"},
        passed_quality(reviewed_at="not-a-date"),
        passed_quality(criterion_level_rationale="short"),
        passed_quality(dimension_scores={"prose": 5}),
        passed_quality(dimension_scores={dimension: 3.0 for dimension in DIMENSIONS}),
        "not-a-review",
    ):
        candidate = record(quality=quality)
        assert _eligible(candidate, canonical_snapshot(candidate)) is False
        assert resolve_canonical_gold_star_answer(QUERY, {"candidate": candidate}) is None


def test_unapproved_candidate_never_becomes_answer_authority():
    candidate = record("CANDIDATE_PENDING_USER_REVIEW", passed_quality())
    assert _eligible(candidate, canonical_snapshot(candidate)) is False
    assert resolve_canonical_gold_star_answer(QUERY, {"candidate": candidate}) is None


def test_current_independently_passed_quality_record_can_be_exactly_served():
    candidate = record(quality=passed_quality())
    assert _current_quality_admitted(candidate, canonical_snapshot(candidate)) is True
    assert _eligible(candidate, canonical_snapshot(candidate)) is True


def test_legacy_approved_record_without_v2_adjudication_remains_migratable():
    # Legacy compatibility is tested against an isolated canonical snapshot,
    # not against the live registry's revoked discernment benchmark.
    candidate = record()
    assert _eligible(candidate, canonical_snapshot(candidate)) is True


def test_exact_general_guide_projection_does_not_resurrect_revoked_canonical_answer():
    # The canonical registry's current revocation must supersede stale copies
    # in the legacy exact-answer registry, not just block semantic retrieval.
    assert resolve_exact_gold_standard(QUERY) is None
