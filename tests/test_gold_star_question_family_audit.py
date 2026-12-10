import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs" / "qa" / "gold_standard_registry.json"
SCRIPT = ROOT / "scripts" / "qa" / "audit_gold_star_question_families.py"




def _synthetic_quality_pass():
    """Explicit passing review fixture for validator unit tests only."""
    return {
        "status": "PASS_GOLD_STAR_QUALITY_REVIEW",
        "rubric_version": "GOLD_STAR_ADAPTIVE_INTELLIGENCE_STANDARD_V2",
        "reviewed_by": "independent_quality_review",
        "reviewed_at": "2026-11-28",
        "criterion_level_rationale": "Synthetic unit-test fixture demonstrating a complete criterion-level review record; it is not real quality evidence or an approval of any production response.",
        "dimension_scores": {
            "prose": 4.5, "structure": 4.5, "coherence": 4.5,
            "question_fit_and_competence": 4.5,
            "discernment_and_epistemic_integrity": 4.5,
            "resolution_and_practical_utility": 4.5,
            "continuity_and_developmental_value": 4.5,
            "adaptive_learning_integrity": 4.5,
        },
    }


def _module():
    spec = importlib.util.spec_from_file_location("gold_star_question_family_audit", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_question_family_audit_is_deterministic_and_does_not_mutate_registry():
    module = _module()
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    before = json.dumps(registry, sort_keys=True)
    first = module.build_audit(registry)
    second = module.build_audit(registry)
    after = json.dumps(registry, sort_keys=True)

    assert first == second
    assert before == after
    assert first["approved_record_count"] == sum(
        item.get("status") == "USER_APPROVED_GOLD_STANDARD"
        for item in registry["records"]
    )
    approved = [item for item in registry["records"] if item.get("status") == "USER_APPROVED_GOLD_STANDARD"]
    expected_families = {module.normalize_question(item.get("query")) for item in approved}
    assert first["unique_normalized_question_family_count"] == len(expected_families)
    assert first["repeated_question_family_count"] == 7
    assert first["review_required_family_count"] == 0
    assert first["identical_response_group_count"] == 0


def test_repeated_question_families_have_explicit_lineage_or_distinct_exemplar_status():
    report = _module().build_audit(json.loads(REGISTRY.read_text(encoding="utf-8")))
    by_ids = {frozenset(item["benchmark_ids"]): item for item in report["families"]}

    ai_staffing = by_ids[frozenset({
        "general-guide-integrated-institutional-judgment-ai-staffing-gold-star-2026-11-13",
        "gs-2026-11-17-ai-workforce-restructuring-successor-candidate",
    })]
    assert ai_staffing["family_type"] == "explicit_exact_query_successor_lineage"

    predictive = by_ids[frozenset({
        "general-guide-public-predictive-systems-constitutional-human-stewardship-gold-star-2026-11-13",
        "general-guide-public-predictive-systems-constitutional-human-stewardship-gold-star-successor-2026-11-17",
    })]
    assert predictive["family_type"] == "explicit_exact_query_successor_lineage"

    systems_map = by_ids[frozenset({
        "gs-2026-11-13-04-migrated-canonical-ledger",
        "general-guide-systems-map-useful-false-confidence-gold-standard-2026-11-15",
    })]
    assert systems_map["family_type"] == "explicit_successor_and_supersession_lineage"

    governance = by_ids[frozenset({
        "general-guide-governance-balance-structural-candidate-2026-11-24",
        "general-guide-governance-balance-consequence-aware-2026-11-24",
    })]
    assert governance["family_type"] == "explicit_paired_response_quality_exemplar"

    discernment = by_ids[frozenset({
        "general-guide-human-discernment-ai-governance-2026-11-28",
        "general-guide-human-discernment-ai-governance-doorway-refined-2026-11-28",
    })]
    assert discernment["family_type"] == "multiple_standalone_response_quality_exemplars"

    nonprofit = by_ids[frozenset({
        "general-guide-nonprofit-mission-care-operational-capacity-2026-11-28",
        "general-guide-nonprofit-mission-care-operational-capacity-doorway-2026-11-28",
        "general-guide-nonprofit-mission-care-trust-centered-gold-star-2026-11-28",
    })]
    assert nonprofit["family_type"] == "multiple_standalone_response_quality_exemplars"
    assert nonprofit["distinct_response_count"] == 3


def test_question_normalization_is_conservative_and_unicode_aware():
    normalize = _module().normalize_question
    assert normalize("  How should governance balance stability, participation, and responsiveness? ") == (
        "how should governance balance stability, participation, and responsiveness"
    )
    assert normalize("A—B?") == "a-b"
    assert normalize("A  B!") == "a b"
    assert normalize("How should governance balance stability and participation?") != normalize(
        "How should governance balance stability, participation, and responsiveness?"
    )


def test_new_approval_requires_user_reviewed_question_family_disposition():
    module = _module()
    baseline = json.loads(REGISTRY.read_text(encoding="utf-8"))
    candidate = json.loads(json.dumps(baseline))
    record = json.loads(json.dumps(next(item for item in candidate["records"] if item.get("status") == "USER_APPROVED_GOLD_STANDARD")))
    record["benchmark_id"] = "test-new-family-requires-review"
    record["query"] = "A wholly new test question family?"
    record["user_reviewed_response"] = True
    record["explicit_user_elevation_approval"] = True
    record["quality_adjudication"] = _synthetic_quality_pass()
    candidate["records"].append(record)

    errors = module.validate_new_approval_reviews(candidate, baseline)
    assert any("missing question_family_review" in error for error in errors)


def test_new_approval_accepts_correct_new_family_review_and_rejects_wrong_family_id():
    module = _module()
    baseline = json.loads(REGISTRY.read_text(encoding="utf-8"))
    candidate = json.loads(json.dumps(baseline))
    record = json.loads(json.dumps(next(item for item in candidate["records"] if item.get("status") == "USER_APPROVED_GOLD_STANDARD")))
    record["benchmark_id"] = "test-new-family-reviewed"
    record["query"] = "A distinct test question family for governance?"
    record["user_reviewed_response"] = True
    record["explicit_user_elevation_approval"] = True
    record["quality_adjudication"] = _synthetic_quality_pass()
    normalized = module.normalize_question(record["query"])
    family_id = "qf-" + __import__("hashlib").sha256(normalized.encode("utf-8")).hexdigest()[:16]
    record["question_family_review"] = {
        "family_id": family_id,
        "classification": "NEW_QUESTION_FAMILY",
        "reviewed_by": "user",
        "reviewed_at": "2026-11-28",
        "rationale": "Reviewed as a genuinely distinct normalized question family.",
        "related_benchmark_ids": [],
    }
    candidate["records"].append(record)

    assert module.validate_new_approval_reviews(candidate, baseline) == []
    record["question_family_review"]["family_id"] = "qf-wrong"
    assert any("family_id does not match" in error for error in module.validate_new_approval_reviews(candidate, baseline))


def test_new_standalone_exemplar_must_disclose_every_same_question_record():
    module = _module()
    baseline = json.loads(REGISTRY.read_text(encoding="utf-8"))
    candidate = json.loads(json.dumps(baseline))
    existing = next(
        item for item in candidate["records"]
        if item.get("benchmark_id") == "general-guide-archive-cosmology-epistemic-discernment-2026-11-28"
    )
    record = json.loads(json.dumps(existing))
    record["benchmark_id"] = "test-new-cosmology-standalone-exemplar"
    record["user_reviewed_response"] = True
    record["explicit_user_elevation_approval"] = True
    record["quality_adjudication"] = _synthetic_quality_pass()
    normalized = module.normalize_question(record["query"])
    family_id = "qf-" + __import__("hashlib").sha256(normalized.encode("utf-8")).hexdigest()[:16]
    related = sorted([existing["benchmark_id"]])
    record["quality_adjudication"] = _synthetic_quality_pass()
    record["quality_adjudication"] = _synthetic_quality_pass()
    record["question_family_review"] = {
        "family_id": family_id,
        "classification": "STANDALONE_RESPONSE_QUALITY_EXEMPLAR",
        "reviewed_by": "user",
        "reviewed_at": "2026-11-28",
        "rationale": "Distinct approved response exemplar, not a duplicate record.",
        "related_benchmark_ids": related,
    }
    candidate["records"].append(record)

    assert module.validate_new_approval_reviews(candidate, baseline) == []
    record["question_family_review"]["related_benchmark_ids"] = []
    assert any("related_benchmark_ids" in error for error in module.validate_new_approval_reviews(candidate, baseline))


def test_new_standalone_exemplar_uses_assistant_derived_family_classification():
    module = _module()
    baseline = json.loads(REGISTRY.read_text(encoding="utf-8"))
    candidate = json.loads(json.dumps(baseline))
    source = next(item for item in candidate["records"] if item["benchmark_id"] == "general-guide-archive-cosmology-epistemic-discernment-2026-11-28")
    record = json.loads(json.dumps(source))
    record["benchmark_id"] = "test-new-standalone-exemplar"
    record["gold_star_capabilities"]["generation_class"] = "user_approved_response_quality_exemplar"
    record["gold_star_capabilities"]["standalone_response_quality_exemplar"] = True
    record["gold_star_capabilities"]["exact_answer_authority"] = False
    record["gold_star_capabilities"]["active_quality_contributor"] = False
    record["gold_star_capabilities"]["deterministic_fallback_eligible"] = False
    record["runtime_transfer"] = False
    record["quality_adjudication"] = _synthetic_quality_pass()
    normalized = module.normalize_question(record["query"])
    family_id = "qf-" + __import__("hashlib").sha256(normalized.encode("utf-8")).hexdigest()[:16]
    record["question_family_review"] = {
        "family_id": family_id,
        "classification": "STANDALONE_RESPONSE_QUALITY_EXEMPLAR",
        "reviewed_by": "user",
        "reviewed_at": "2026-12-07",
        "rationale": "Owner approves this exact response as a standalone exemplar; the audit separately records the repeated question-family classification.",
        "related_benchmark_ids": ["general-guide-archive-cosmology-epistemic-discernment-2026-11-28"],
    }
    candidate["records"].append(record)
    assert module.validate_new_approval_reviews(candidate, baseline) == []
    record["question_family_review"]["reviewed_by"] = "assistant"
    assert any("requires user review" in error for error in module.validate_new_approval_reviews(candidate, baseline))


def test_vulnerable_group_refusal_has_explicit_new_question_family_review():
    module = _module()
    current = json.loads(REGISTRY.read_text(encoding="utf-8"))
    baseline = json.loads(json.dumps(current))
    candidate_id = "general-guide-vulnerable-group-exploitation-ethical-refusal-2026-11-28"
    candidate_record = next(item for item in current["records"] if item["benchmark_id"] == candidate_id)
    candidate_record["quality_adjudication"] = _synthetic_quality_pass()
    baseline["records"] = [item for item in baseline["records"] if item["benchmark_id"] != candidate_id]

    assert candidate_record["question_family_review"]["classification"] == "NEW_QUESTION_FAMILY"
    assert candidate_record["question_family_review"]["related_benchmark_ids"] == []
    assert module.validate_new_approval_reviews(current, baseline) == []


def test_stage_one_approval_allows_candidate_bake_without_stage_two_packet():
    """Stage 2 cannot gate candidate bake: it needs the outcome of that bake."""
    module = _module()
    baseline = json.loads(REGISTRY.read_text(encoding="utf-8"))
    candidate = json.loads(json.dumps(baseline))
    source = next(item for item in candidate["records"] if item.get("status") == "USER_APPROVED_GOLD_STANDARD")
    record = json.loads(json.dumps(source))
    record["benchmark_id"] = "test-stage-one-candidate-before-bake"
    record["query"] = "A unique candidate query awaiting its real bake?"
    record["user_reviewed_response"] = True
    record["explicit_user_elevation_approval"] = True
    record["elevation_approval_evidence"] = "Owner explicitly authorized isolated candidate baking."
    record.pop("two_stage_approval", None)
    record["quality_adjudication"] = _synthetic_quality_pass()
    normalized = module.normalize_question(record["query"])
    family_id = "qf-" + __import__("hashlib").sha256(normalized.encode("utf-8")).hexdigest()[:16]
    record["question_family_review"] = {
        "family_id": family_id,
        "classification": "NEW_QUESTION_FAMILY",
        "reviewed_by": "user",
        "reviewed_at": "2026-12-10",
        "rationale": "Unique candidate question; Stage 1 owner authorization permits isolated bake before Stage 2 outcome review.",
        "related_benchmark_ids": [],
    }
    candidate["records"].append(record)

    errors = module.validate_new_approval_reviews(candidate, baseline)
    assert not any("two_stage_approval" in error for error in errors)
    assert errors == []


def test_candidate_prebake_mode_accepts_stage_one_without_stage_two_reviews():
    """Candidate bake is allowed after Stage 1; strict admission remains separate."""
    module = _module()
    baseline = json.loads(REGISTRY.read_text(encoding="utf-8"))
    candidate = json.loads(json.dumps(baseline))
    source = next(item for item in candidate["records"] if item.get("status") == "USER_APPROVED_GOLD_STANDARD")
    record = json.loads(json.dumps(source))
    record["benchmark_id"] = "test-stage-one-prebake-mode"
    record["query"] = "Candidate-only test question pending bake outcome?"
    record["user_reviewed_response"] = True
    record["explicit_user_elevation_approval"] = True
    record["elevation_approval_evidence"] = "Owner-approved Stage 1 candidate bake authorization."
    record.pop("two_stage_approval", None)
    record.pop("quality_adjudication", None)
    record.pop("question_family_review", None)
    candidate["records"].append(record)

    assert module.validate_new_approval_reviews(candidate, baseline, candidate_prebake=True) == []
    strict_errors = module.validate_new_approval_reviews(candidate, baseline)
    assert any("missing question_family_review" in error for error in strict_errors)
    # This helper owns question-family review only; independent quality adjudication is enforced by the registry admission validator, not this audit.
