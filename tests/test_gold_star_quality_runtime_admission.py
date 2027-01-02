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
        "benchmark_id": "general-guide-discernment-under-overload-2026-12-08",
        "status": status,
        "query": QUERY,
        "expected_response": RESPONSE,
        "gold_star_capabilities": {"exact_answer_authority": True},
    }
    if quality is not None:
        item["quality_adjudication"] = quality
    return item


def canonical_snapshot(candidate):
    # Synthetic canonical snapshot for isolated admission-unit tests. The
    # actual revoked registry record is still tested against the real registry.
    return {candidate["benchmark_id"]: [candidate]}


def test_revoked_quality_record_is_not_current_answer_authority():
    candidate = record("QUALITY_REVOKED_PENDING_REBUILD", {
        "status": "FAIL_GOLD_STAR_QUALITY_REVIEW",
        "rubric_version": "GOLD_STAR_ADAPTIVE_INTELLIGENCE_STANDARD_V2",
        "reviewed_by": "independent_quality_review",
    })
    assert _current_quality_admitted(candidate, canonical_snapshot(candidate)) is False
    assert _eligible(candidate, canonical_snapshot(candidate)) is False
    assert resolve_canonical_gold_star_answer(QUERY, {"candidate": candidate}) is None


def test_failed_quality_disposition_blocks_even_if_registry_status_says_approved():
    candidate = record(quality={
        "status": "FAIL_GOLD_STAR_QUALITY_REVIEW",
        "rubric_version": "GOLD_STAR_ADAPTIVE_INTELLIGENCE_STANDARD_V2",
        "reviewed_by": "independent_quality_review",
    })
    assert _eligible(candidate, canonical_snapshot(candidate)) is False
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
    # Existing approved records predate v2 adjudication; preserve compatibility.
    candidate = record()
    assert _eligible(candidate, canonical_snapshot(candidate)) is True


def test_exact_general_guide_projection_does_not_resurrect_revoked_canonical_answer():
    # The canonical registry's current revocation must supersede stale copies
    # in the legacy exact-answer registry, not just block semantic retrieval.
    assert resolve_exact_gold_standard(QUERY) is None



def test_january_2027_owner_approved_gold_stars_are_exactly_served_without_transfer():
    from general_guide_gold_standards import load_approved_standards

    expected_ids = {
        "constitutional_foundations",
        "contradictory_archive_documents",
        "governance_architecture",
        "stewardship_vs_coercive_control",
        "principles_to_practice",
        "incomplete_ambiguous_evidence",
        "intentional_community_application",
    }
    standards = load_approved_standards()
    matched_ids = set()
    for record in standards.values():
        if record.get("benchmark_id") not in expected_ids:
            continue
        capabilities = record.get("gold_star_capabilities") or {}
        assert capabilities.get("exact_answer_authority") is True
        assert capabilities.get("exact_question_only_serving") is True
        assert capabilities.get("active_quality_contributor") is False
        assert capabilities.get("deterministic_fallback_eligible") is False
        assert capabilities.get("bounded_same_theme_family_transfer") is False
        delivered = resolve_canonical_gold_star_answer(record["query"], standards)
        assert delivered is not None
        assert delivered["benchmark_id"] == record["benchmark_id"]
        assert delivered["match_type"] == "exact"
        assert delivered["canonical_response"] == record["expected_response"]
        matched_ids.add(record["benchmark_id"])
    assert matched_ids == expected_ids
