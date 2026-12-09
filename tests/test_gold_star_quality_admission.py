from gold_star_quality_admission import gold_star_quality_admitted, DIMENSIONS

def passed():
    return {"status":"PASS_GOLD_STAR_QUALITY_REVIEW","rubric_version":"GOLD_STAR_ADAPTIVE_INTELLIGENCE_STANDARD_V2","reviewed_by":"independent_quality_review","reviewed_at":"2026-12-09","criterion_level_rationale":"Independent criterion-level review confirms question fit, epistemic integrity, resolution, and adaptive integrity across all dimensions.","dimension_scores":{d:4.5 for d in DIMENSIONS}}

def test_revoked_or_pending_quality_fails_closed_even_with_owner_approval():
    for status in ("QUALITY_REVOKED_PENDING_REBUILD","FAIL_GOLD_STAR_QUALITY_REVIEW","QUALITY_REVIEW_PENDING","NEEDS_REBUILD","NOT_ADMITTED"):
        assert not gold_star_quality_admitted({"status":status,"explicit_user_elevation_approval":True})

def test_failed_or_malformed_adjudication_blocks_approved_record():
    for q in ({"status":"FAIL_GOLD_STAR_QUALITY_REVIEW"},{"status":"PASS_GOLD_STAR_QUALITY_REVIEW","rubric_version":"wrong"},"malformed"):
        assert not gold_star_quality_admitted({"status":"USER_APPROVED_GOLD_STANDARD","quality_adjudication":q})

def test_complete_quality_pass_admits_quality_only_not_runtime_authority():
    record={"status":"USER_APPROVED_GOLD_STANDARD","quality_adjudication":passed()}
    assert gold_star_quality_admitted(record)
    assert record.get("gold_star_capabilities") is None

def test_legacy_approved_without_v2_review_remains_compatible():
    assert gold_star_quality_admitted({"status":"USER_APPROVED_GOLD_STANDARD"})
    assert not gold_star_quality_admitted({"status":"CANDIDATE_PENDING_USER_REVIEW"})

def test_low_or_missing_dimension_fails_closed():
    q=passed(); q["dimension_scores"]["discernment_and_epistemic_integrity"]=3.0
    assert not gold_star_quality_admitted({"status":"USER_APPROVED_GOLD_STANDARD","quality_adjudication":q})
