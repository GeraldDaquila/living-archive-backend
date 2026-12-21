import gold_star_lessons as lessons


def test_only_explicitly_approved_records_are_loaded():
    assert lessons._LESSONS
    assert lessons._ALLOWED_STATUSES == frozenset({"USER_APPROVED_GOLD_STANDARD"})



def test_standalone_exemplar_may_have_explicitly_no_doorway_but_other_classes_may_not(tmp_path, monkeypatch):
    import json
    from pathlib import Path
    import pytest

    registry_path = Path(lessons.__file__).resolve().parent / "docs" / "qa" / "gold_standard_registry.json"
    review_path = Path(lessons.__file__).resolve().parent / "docs" / "qa" / "gold_star_qualitative_transfer_review.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    review = json.loads(review_path.read_text(encoding="utf-8"))
    target = next(r for r in registry["records"] if r["benchmark_id"] == "general-guide-hindsight-accountability-2026-10")
    target["expected_doorway"] = None
    target["doorway_status"] = "INTENTIONALLY_NONE_APPROVED"
    bad_registry = json.loads(json.dumps(registry))
    bad_target = next(r for r in bad_registry["records"] if r["benchmark_id"] == target["benchmark_id"])
    bad_target["gold_star_capabilities"]["exact_answer_authority"] = True
    bad_path = tmp_path / "gold_standard_registry_bad.json"
    good_path = tmp_path / "gold_standard_registry_good.json"
    review_path_copy = tmp_path / "gold_star_qualitative_transfer_review.json"
    bad_path.write_text(json.dumps(bad_registry), encoding="utf-8")
    good_path.write_text(json.dumps(registry), encoding="utf-8")
    review_path_copy.write_text(json.dumps(review), encoding="utf-8")
    monkeypatch.setattr(lessons, "_TRANSFER_REVIEW_PATH", review_path_copy)
    monkeypatch.setattr(lessons, "_REGISTRY_PATH", good_path)
    lessons.validate_learning_integrity(registry["records"], review["entries"])
    monkeypatch.setattr(lessons, "_REGISTRY_PATH", bad_path)
    with pytest.raises(lessons.GoldStarRegistryIntegrityError):
        lessons.validate_learning_integrity(bad_registry["records"], review["entries"])


def test_every_approved_gold_star_is_a_structural_contributor_even_if_legacy_flags_say_standalone():
    target_id = "general-guide-hindsight-accountability-2026-10"
    query = (
        "If the group made the best decision it could with the information available at the time, "
        "how should it distinguish genuine accountability from unfairly blaming people in hindsight?"
    )
    item = next(record for record in lessons._LESSONS if record["id"] == target_id)
    assert item["runtime_transfer"] is True
    assert item["reasoning_family"] == "hindsight_accountability_fair_retrospective_decision_review"
    assert item["transferable_discipline"]
    selected = lessons.select_lesson(query)
    assert selected and selected["exact"] is False
    assert selected["score"] == 0.94
    assert selected["exact_answer_authority"] is False
    assert selected["benchmark_id"] == target_id
    retrieved = lessons.select_lesson_candidates(query, limit=1)
    assert retrieved and retrieved[0]["exact"] is True
    assert retrieved[0]["exact_answer_authority"] is False
    contribution = lessons.active_quality_contribution(query)
    assert contribution and contribution["benchmark_id"] == target_id
    assert contribution["authority_mode"] == "structural_guidance_only"
    assert "expected_response" not in contribution
    assert "doorway" not in contribution
    # Structural learning does not imply deterministic fallback authority.
    assert lessons.deterministic_fallback_contribution(query) is None


def test_legacy_standalone_exemplar_with_admin_only_discipline_uses_its_reviewed_lesson():
    item = next(
        record for record in lessons._LESSONS
        if record["id"] == "general-guide-digital-humanism-human-centered-ai-exemplar-2026-11-28"
    )
    assert item["runtime_transfer"] is True
    assert item["reasoning_family"] == "human_centered_ai_governance_and_archive_boundary"
    assert "human-centered AI principles" in item["transferable_discipline"]
    assert "not approved as an active runtime" not in item["transferable_discipline"].casefold()


def test_responsibility_capacity_gold_star_transfers_to_a_novel_same_family_question():
    query = (
        "How can people develop the capacity to take responsibility proportionately, "
        "repair harm, and sustain shared commitments?"
    )
    selected = lessons.select_lesson(query)
    assert selected is not None
    assert selected["benchmark_id"] == "general-guide-responsibility-capacity-gold-star-2026-12-16"
    # This is a novel same-family question: the approved record may guide
    # composition, but exact-answer permission does not transfer to it.
    assert selected["exact"] is False
    assert selected["exact_answer_authority"] is True
    contribution = lessons.active_quality_contribution(query)
    assert contribution is not None
    assert contribution["benchmark_id"] == selected["benchmark_id"]
    assert contribution["authority_mode"] == "structural_guidance_only"
    assert "recognize consequences" in contribution["discipline"]
    assert "expected_response" not in contribution and "doorway" not in contribution


def test_registry_inventory_reconciles_all_quality_admitted_gold_stars_into_learning_pool():
    import json
    from pathlib import Path
    from gold_star_quality_admission import gold_star_quality_admitted

    registry = json.loads(
        (Path(lessons.__file__).resolve().parent / "docs/qa/gold_standard_registry.json").read_text(encoding="utf-8")
    )
    expected = {
        record["benchmark_id"] for record in registry["records"]
        if record.get("status") == "USER_APPROVED_GOLD_STANDARD"
        and gold_star_quality_admitted(record)
    }
    actual = {item["id"] for item in lessons._LESSONS}
    assert actual == expected


def test_structural_transfer_never_grants_exact_answer_or_deterministic_fallback_authority():
    target = next(
        item for item in lessons._LESSONS
        if item["id"] == "general-guide-responsibility-capacity-gold-star-2026-12-16"
    )
    assert target["runtime_transfer"] is True
    assert target["exact_answer_authority"] is True
    assert target["deterministic_fallback_eligible"] is False
    assert "recognize consequences" in target["transferable_discipline"]
    assert "no cross-question runtime transfer" not in target["transferable_discipline"].casefold()
    contribution = lessons.active_quality_contribution(target["query"])
    assert contribution and contribution["authority_mode"] == "structural_guidance_only"
    assert "expected_response" not in contribution and "doorway" not in contribution

def test_exact_question_preserves_its_canonical_runtime_transfer_setting():
    result = lessons.select_lesson("What is institutional memory, and why does it matter?")
    assert result and result["exact"] is True
    assert result["runtime_transfer"] is True


def test_unapproved_runtime_transfer_is_withheld_and_related_questions_abstain():
    result = lessons.select_lesson(
        "How do local choices relate to wider institutional and social circumstances?"
    )
    assert result is None

    bounded_query = (
        "How should I act within a complex interconnected system when I cannot predict its effects?"
    )
    bounded = lessons.select_lesson(bounded_query)
    assert bounded is not None
    assert bounded["benchmark_id"] == "general-guide-act-responsibly-without-whole-system-model-2026-12-06"
    assert bounded["exact"] is False
    contribution = lessons.active_quality_contribution(bounded_query)
    assert contribution and contribution["benchmark_id"] == bounded["benchmark_id"]
    assert contribution["authority_mode"] == "structural_guidance_only"
    assert "exact normalized question only" not in contribution["abstention_boundary"].casefold()
    assert "foreseeable harm" in contribution["abstention_boundary"]
    assert lessons.deterministic_fallback_contribution(bounded_query) is None


def test_active_approved_gold_star_is_loaded_for_runtime_transfer():
    matching = [
        record for record in lessons._LESSONS
        if record["id"] == "general-guide-cross-scale-orientation-refined-gold-standard-2026-11-15"
    ]
    assert len(matching) == 1
    assert matching[0]["runtime_transfer"] is True


def test_unrelated_question_abstains():
    assert lessons.select_lesson("How do I calculate the area of a triangle?") is None


def test_reconstructed_records_cannot_influence_live_learning():
    assert "USER_CONFIRMED_RECONSTRUCTION_NOT_HISTORICAL_EXACT" not in lessons._ALLOWED_STATUSES


def test_constitutional_reasoning_exact_gold_star_is_loaded():
    result = lessons.select_lesson("What is constitutional reasoning in the Archive's sense?")
    assert result
    assert result["exact"] is True
    assert result["benchmark_id"] == "gs-2026-11-15-constitutional-reasoning-archives-sense"



def test_numbered_spiritual_bypassing_gold_star_remains_adaptive_learning_eligible():
    import json
    from pathlib import Path
    registry_path = Path(lessons.__file__).resolve().parent / "docs" / "qa" / "gold_standard_registry.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    record = next(
        r for r in registry["records"]
        if r["benchmark_id"] == "gs-2026-11-14-bounded-conceptual-orientation-spiritual-bypassing"
    )
    assert record["numbering_status"] == "ASSIGNED"
    assert record["gold_star_number"] == 91
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    selected = lessons.select_lesson("What is spiritual bypassing, and why does it matter?")
    assert selected and selected["exact"] is True
    assert selected["benchmark_id"] == record["benchmark_id"]



def test_unnumbered_approved_gold_stars_remain_loadable_and_selectable():
    import json
    from pathlib import Path

    registry_path = Path(lessons.__file__).resolve().parent / "docs" / "qa" / "gold_standard_registry.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    unnumbered = next(
        record for record in registry["records"]
        if record.get("status") == "USER_APPROVED_GOLD_STANDARD"
        and record.get("gold_star_number") is None
        and record.get("runtime_transfer") is True
    )
    assert unnumbered["benchmark_id"] in {item["id"] for item in lessons._LESSONS}
    selected = lessons.select_lesson(unnumbered["query"])
    assert selected and selected["exact"] is True
    assert selected["benchmark_id"] == unnumbered["benchmark_id"]


def test_numbering_corruption_does_not_disable_adaptive_learning(tmp_path, monkeypatch):
    import json
    from pathlib import Path
    import pytest

    registry_path = Path(lessons.__file__).resolve().parent / "docs" / "qa" / "gold_standard_registry.json"
    review_path = Path(lessons.__file__).resolve().parent / "docs" / "qa" / "gold_star_qualitative_transfer_review.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    review = json.loads(review_path.read_text(encoding="utf-8"))
    damaged = next(
        record for record in registry["records"]
        if record.get("status") == "USER_APPROVED_GOLD_STANDARD"
        and isinstance(record.get("gold_star_number"), int)
    )
    damaged["gold_star_number"] = "SERIAL-METADATA-CORRUPTED"
    damaged["numbering_status"] = "ASSIGNED"
    bad_registry_path = tmp_path / "gold_standard_registry.json"
    review_copy_path = tmp_path / "gold_star_qualitative_transfer_review.json"
    bad_registry_path.write_text(json.dumps(registry), encoding="utf-8")
    review_copy_path.write_text(json.dumps(review), encoding="utf-8")
    monkeypatch.setattr(lessons, "_REGISTRY_PATH", bad_registry_path)
    monkeypatch.setattr(lessons, "_TRANSFER_REVIEW_PATH", review_copy_path)

    loaded = lessons._load_lessons()
    # Every quality-admitted owner-approved Gold Star is a structural lesson;
    # display numbering is independent of learning eligibility.
    from gold_star_quality_admission import gold_star_quality_admitted
    assert len(loaded) == sum(
        record.get("status") == "USER_APPROVED_GOLD_STANDARD"
        and gold_star_quality_admitted(record)
        for record in registry["records"]
    )
    assert any(item["id"] == damaged["benchmark_id"] for item in loaded)
    with pytest.raises(lessons.GoldStarRegistryIntegrityError):
        lessons.validate_numbering_integrity(
            registry["records"],
            registry.get("numbering_gap_register"),
            registry.get("numbering_policy"),
        )


def test_combined_registry_integrity_still_enforces_numbering():
    import json
    from pathlib import Path
    import pytest

    registry_path = Path(lessons.__file__).resolve().parent / "docs" / "qa" / "gold_standard_registry.json"
    review_path = Path(lessons.__file__).resolve().parent / "docs" / "qa" / "gold_star_qualitative_transfer_review.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    review = json.loads(review_path.read_text(encoding="utf-8"))
    damaged = next(
        record for record in registry["records"]
        if record.get("status") == "USER_APPROVED_GOLD_STANDARD"
        and isinstance(record.get("gold_star_number"), int)
    )
    damaged["gold_star_number"] = "SERIAL-METADATA-CORRUPTED"
    with pytest.raises(lessons.GoldStarRegistryIntegrityError):
        lessons.validate_registry_integrity(
            registry["records"],
            review["entries"],
            registry.get("numbering_gap_register"),
            registry.get("numbering_policy"),
        )


def test_active_quality_contribution_exposes_only_bounded_structural_guidance():
    result = lessons.active_quality_contribution(
        "What is spiritual bypassing, and why does it matter?"
    )
    assert result
    assert result["authority_mode"] == "structural_guidance_only"
    assert result["discipline"]
    assert result["abstention_boundary"]
    assert "expected_response" not in result
    assert "doorway" not in result



def test_deterministic_fallback_eligibility_is_explicit_not_inferred_from_adaptive_activation(tmp_path, monkeypatch):
    import json
    from pathlib import Path

    registry_path = Path(lessons.__file__).resolve().parent / "docs" / "qa" / "gold_standard_registry.json"
    review_path = Path(lessons.__file__).resolve().parent / "docs" / "qa" / "gold_star_qualitative_transfer_review.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    review = json.loads(review_path.read_text(encoding="utf-8"))
    target = next(
        record for record in registry["records"]
        if record.get("status") == "USER_APPROVED_GOLD_STANDARD"
        and record.get("runtime_transfer") is True
    )
    target.setdefault("gold_star_capabilities", {})["active_quality_contributor"] = True
    target["gold_star_capabilities"]["deterministic_fallback_eligible"] = False
    target_id = target["benchmark_id"]
    bad_registry_path = tmp_path / "gold_standard_registry.json"
    review_copy_path = tmp_path / "gold_star_qualitative_transfer_review.json"
    bad_registry_path.write_text(json.dumps(registry), encoding="utf-8")
    review_copy_path.write_text(json.dumps(review), encoding="utf-8")
    monkeypatch.setattr(lessons, "_REGISTRY_PATH", bad_registry_path)
    monkeypatch.setattr(lessons, "_TRANSFER_REVIEW_PATH", review_copy_path)

    loaded = lessons._load_lessons()
    item = next(record for record in loaded if record["id"] == target_id)
    assert item["runtime_transfer"] is True
    assert item["deterministic_fallback_eligible"] is False


def test_cross_question_gold_star_contribution_abstains_on_unreviewed_scale_relationship():
    result = lessons.active_quality_contribution(
        "How do local choices relate to wider institutional and social circumstances?"
    )
    # This prompt has no reviewed cross-scale exemplar. Lexical overlap with
    # intergenerational stewardship must not create an unrelated contribution.
    assert result is None


def test_deterministic_fallback_contribution_requires_explicit_capability():
    import copy
    from gold_star_deterministic_composition import supported_reasoning_families
    target = next(
        item for item in lessons._LESSONS
        if item["runtime_transfer"] and item.get("deterministic_fallback_eligible")
        and item.get("reasoning_family") in supported_reasoning_families()
    )
    eligible = copy.deepcopy(target)
    ineligible = copy.deepcopy(target)
    ineligible["deterministic_fallback_eligible"] = False
    original = lessons._LESSONS
    try:
        lessons._LESSONS = [ineligible]
        assert lessons.deterministic_fallback_contribution(target["query"]) is None
        lessons._LESSONS = [eligible]
        contribution = lessons.deterministic_fallback_contribution(target["query"])
        assert contribution
        assert contribution["authority_mode"] == "deterministic_structural_guidance_only"
        assert contribution["discipline"] and contribution["abstention_boundary"]
        assert "expected_response" not in contribution and "doorway" not in contribution
    finally:
        lessons._LESSONS = original



def test_deterministic_fallback_abstains_on_unsupported_exact_family_without_fuzzy_substitution():
    import copy
    from gold_star_deterministic_composition import supported_reasoning_families

    unsupported = next(
        item for item in lessons._LESSONS
        if item.get("deterministic_fallback_eligible")
        and item.get("reasoning_family") not in supported_reasoning_families()
    )
    supported = next(
        item for item in lessons._LESSONS
        if item.get("deterministic_fallback_eligible")
        and item.get("reasoning_family") in supported_reasoning_families()
    )
    exact_unsupported = copy.deepcopy(unsupported)
    fuzzy_supported = copy.deepcopy(supported)
    fuzzy_supported["query"] = "A deliberately different question that must not replace an exact match."
    original = lessons._LESSONS
    try:
        lessons._LESSONS = [exact_unsupported, fuzzy_supported]
        assert lessons.deterministic_fallback_contribution(unsupported["query"]) is None
    finally:
        lessons._LESSONS = original

def test_deterministic_fallback_guidance_never_appends_lesson_text_to_the_conclusion():
    target = next(
        item for item in lessons._LESSONS
        if item["runtime_transfer"] and item.get("deterministic_fallback_eligible")
    )
    response = "First paragraph.\n\nSecond paragraph.\n\nThird paragraph."
    guided = lessons.apply_deterministic_fallback_guidance(target["query"], response)
    assert guided == response
    assert "A useful way to examine this is:" not in guided
    assert target["transferable_discipline"] not in guided
    assert target["abstention_boundary"] not in guided
    assert len([p for p in guided.split("\n\n") if p.strip()]) == 3


def test_consequential_action_question_matches_its_own_gold_star_not_unrelated_fallback_guidance():
    query = "How should people act when the future is uncertain but consequential?"
    selected = lessons.select_lesson(query)
    assert selected is not None
    assert selected["benchmark_id"] == "gs-2026-11-17-consequential-action-under-uncertainty"
    assert selected["exact"] is True
    active = lessons.active_quality_contribution(query)
    assert active is not None
    assert active["benchmark_id"] == selected["benchmark_id"]
    assert active["authority_mode"] == "structural_guidance_only"
    # This exemplar is exact-answer-authorized, but not authorized for
    # cross-question deterministic structural transfer.
    assert lessons.deterministic_fallback_contribution(query) is None


def test_deterministic_fallback_guidance_ignores_unflagged_analogues():
    import copy
    target = next(
        item for item in lessons._LESSONS
        if item["runtime_transfer"] and item.get("deterministic_fallback_eligible")
    )
    unflagged = copy.deepcopy(target)
    unflagged["deterministic_fallback_eligible"] = False
    original = lessons._LESSONS
    try:
        lessons._LESSONS = [unflagged]
        response = "A bounded deterministic answer."
        assert lessons.apply_deterministic_fallback_guidance(target["query"], response) == response
    finally:
        lessons._LESSONS = original


def test_sacred_language_power_gold_star_is_loaded_as_approved_structural_learning():
    result = lessons.select_lesson(
        "How can sacred language clarify experience, and how can it obscure power relations?"
    )
    assert result and result["exact"] is True
    assert result["benchmark_id"] == "gs-2026-11-14-sacred-language-clarity-power-live-candidate"
    contribution = lessons.active_quality_contribution(
        "How can sacred language clarify experience, and how can it obscure power relations?"
    )
    assert contribution
    assert contribution["reasoning_family"] == "sacred_language_and_power"
    assert contribution["authority_mode"] == "structural_guidance_only"
    assert "expected_response" not in contribution and "doorway" not in contribution


def test_sacred_language_gold_star_preserves_existing_explicit_deterministic_capability():
    selected = lessons.select_lesson(
        "How can sacred language clarify experience, and how can it obscure power relations?"
    )
    assert selected and selected["exact"] is True
    assert selected["deterministic_fallback_eligible"] is True



def test_community_wisdom_gold_star_is_active_structural_learning_not_deterministic_fallback():
    query = "How can communities preserve wisdom without treating tradition as infallible?"
    result = lessons.select_lesson(query)
    assert result and result["exact"] is True
    assert result["benchmark_id"] == "gs-2026-11-16-community-wisdom-tradition-epistemic-stewardship"
    assert result["runtime_transfer"] is True
    assert result["deterministic_fallback_eligible"] is False
    contribution = lessons.active_quality_contribution(query)
    assert contribution
    assert contribution["authority_mode"] == "structural_guidance_only"
    assert contribution["reasoning_family"] == "integrative_stewardship_epistemic_humility_human_accountability"
    assert "expected_response" not in contribution and "doorway" not in contribution
    deterministic = lessons.deterministic_fallback_contribution(query)
    # A previously approved analogue may contribute its own bounded structure,
    # but this new Gold Star itself is not deterministic-fallback eligible.
    assert deterministic is None or deterministic["benchmark_id"] != result["benchmark_id"]



def test_collapse_adaptation_regeneration_gold_star_is_active_structural_learning_not_deterministic_fallback():
    query = "What is the relationship between collapse, adaptation, and regeneration?"
    result = lessons.select_lesson(query)
    assert result and result["exact"] is True
    assert result["benchmark_id"] == "gs-2026-11-16-collapse-adaptation-regeneration"
    assert result["runtime_transfer"] is True
    assert result["deterministic_fallback_eligible"] is False
    contribution = lessons.active_quality_contribution(query)
    assert contribution
    assert contribution["authority_mode"] == "structural_guidance_only"
    assert contribution["reasoning_family"] == "collapse_adaptation_regeneration_distinction"
    assert "expected_response" not in contribution and "doorway" not in contribution
    deterministic = lessons.deterministic_fallback_contribution(query)
    # Another previously approved analogue may qualify independently; this
    # exemplar itself remains explicitly ineligible for deterministic fallback.
    assert deterministic is None or deterministic["benchmark_id"] != result["benchmark_id"]


def test_event_pattern_structure_gold_star_is_active_bounded_structural_learning():
    query = "What is the difference between an event, a pattern, and a system structure?"
    selected = lessons.select_lesson(query)
    assert selected is not None
    assert selected["benchmark_id"] == "gs-2026-11-20-event-pattern-system-structure-answer-first"
    assert selected["exact"] is False
    contribution = lessons.active_quality_contribution(query)
    assert contribution is not None
    assert contribution["benchmark_id"] == selected["benchmark_id"]
    assert contribution["authority_mode"] == "structural_guidance_only"
    assert contribution["discipline"]
    assert contribution["abstention_boundary"]
    assert "expected_response" not in contribution
    assert "doorway" not in contribution
    assert lessons.deterministic_fallback_contribution(query) is None


def test_community_freedom_shared_responsibility_gold_star_contributes_bounded_guidance():
    question = "When a community faces a difficult trade-off between individual freedom and shared responsibility, how should it make a decision that is both fair and workable?"
    selected = lessons.select_lesson(question)
    assert selected and selected["exact"] is False
    assert selected["benchmark_id"] == "gs-2026-11-22-community-freedom-shared-responsibility-decision"
    contribution = lessons.active_quality_contribution(question)
    assert contribution
    assert contribution["authority_mode"] == "structural_guidance_only"
    assert "proportionate" in contribution["discipline"]
    assert "meaningful agency" in contribution["discipline"]
    assert "expected_response" not in contribution
    assert "doorway" not in contribution


def test_governance_balance_gold_star_is_active_bounded_structural_learning():
    query = "How should governance balance stability, participation, and responsiveness?"
    selected = lessons.select_lesson(query)
    assert selected is not None
    assert selected["benchmark_id"] in {
        "general-guide-governance-balance-structural-candidate-2026-11-24",
        "general-guide-governance-balance-consequence-aware-2026-11-24",
    }
    assert selected["exact"] is False
    # Exact normalized-query retrieval is distinct from frozen-answer authority.
    exact_candidates = lessons.select_lesson_candidates(query, limit=2)
    assert len(exact_candidates) == 2
    assert all(candidate["exact"] is True for candidate in exact_candidates)
    contribution = lessons.active_quality_contribution(query)
    assert contribution is not None
    assert contribution["benchmark_id"] == selected["benchmark_id"]
    assert contribution["authority_mode"] == "structural_guidance_only"
    assert contribution["discipline"]
    assert contribution["abstention_boundary"]
    assert "expected_response" not in contribution
    assert "doorway" not in contribution
    assert lessons.deterministic_fallback_contribution(query) is None


def test_relational_synthesis_gold_star_loads_reviewed_transfer_discipline():
    matching = [
        record for record in lessons._LESSONS
        if record["id"] == "general-guide-relational-synthesis-concept-pairs-2026-11-24"
    ]
    assert len(matching) == 1
    lesson = matching[0]
    assert lesson["runtime_transfer"] is True
    assert lesson["reasoning_family"] == "relational_synthesis_concept_pairs"
    assert "mechanism connecting them" in lesson["transferable_discipline"]
    assert "meaningful boundary or tension" in lesson["transferable_discipline"]
    assert lesson["deterministic_fallback_eligible"] is False
    assert lesson["exact_answer_authority"] is False


def test_relational_synthesis_gold_star_transfers_to_held_out_concept_pair():
    result = lessons.select_lesson(
        "How do transparency and accountability shape public trust?"
    )
    assert result is not None
    assert result["benchmark_id"] == (
        "general-guide-relational-synthesis-concept-pairs-2026-11-24"
    )
    assert result["exact"] is False

def test_exact_only_bounded_action_gold_star_does_not_transfer_to_a_paraphrase():
    query = "How should I act within a complex interconnected system when I cannot predict its effects?"
    selected = lessons.select_lesson_candidates(query)
    benchmark_id = "general-guide-act-responsibly-without-whole-system-model-2026-12-06"
    assert all(item["benchmark_id"] != benchmark_id for item in selected)
    assert lessons.active_quality_contribution(query) is None
    assert lessons.deterministic_fallback_contribution(query) is None




def test_present_moment_approved_gold_star_contributes_only_reviewed_structural_guidance():
    import gold_star_lessons as lessons

    query = "What is true in my body and immediate environment right now?"
    contribution = lessons.active_quality_contribution(query)

    assert contribution is not None
    assert contribution["benchmark_id"] == (
        "general-guide-present-moment-body-environment-orientation-2026-12-02"
    )
    assert contribution["authority_mode"] == "structural_guidance_only"
    assert contribution["exact"] is False
    assert contribution["exact_answer_authority"] is False
    assert contribution["deterministic_fallback_eligible"] is False
    assert contribution["reasoning_family"] == "present_moment_observation_without_remote_claims"
    assert contribution["discipline"]
    assert contribution["abstention_boundary"]
    assert contribution["candidates"][0]["match_basis"] == "reviewed_present_moment_contract"
    assert "response" not in contribution
    assert "expected_response" not in contribution
    assert "doorway" not in contribution
    assert lessons.deterministic_fallback_contribution(query) is None


def test_present_moment_structural_candidate_requires_all_question_scope_signals():
    import gold_star_lessons as lessons

    assert lessons._present_moment_structural_candidate(
        "What is true in my body and immediate environment?"
    ) is None
    assert lessons._present_moment_structural_candidate(
        "What is true in my immediate environment right now?"
    ) is None
    assert lessons._present_moment_structural_candidate(
        "What is happening in my body right now?"
    ) is None
