"""Tests for task-dependent Guide composition and fragmented-knowledge recovery."""

from pathlib import Path

from general_guide_composition import (
    _fragmented_knowledge_recovery,
    _has_fragmented_knowledge_explanation,
    _requires_fragmented_knowledge_explanation,
    enforce_response_contracts,
)

ROOT = Path(__file__).resolve().parents[1]
QUERY = "How does fragmented knowledge impede wise action?"

SCREENSHOT_REGRESSION = (
    "A practical way to approach fragmented knowledge impede wise action is to define the outcome you want, "
    "identify the main constraint, and choose one step small enough to test. Before acting, consider who else "
    "is affected and what could go wrong. Check the result against the original goal and adjust rather than "
    "assuming the first attempt must be final."
)


def test_fragmented_knowledge_question_requires_explanation_not_planning_advice():
    assert _requires_fragmented_knowledge_explanation(QUERY)
    assert _requires_fragmented_knowledge_explanation(
        "Why does siloed information undermine wise decisions?"
    )
    assert not _requires_fragmented_knowledge_explanation(
        "How can I plan a small experiment?"
    )


def test_screenshot_style_generic_checklist_is_replaced_at_final_contract_boundary():
    result = enforce_response_contracts(QUERY, SCREENSHOT_REGRESSION)
    paragraphs = [p.strip() for p in result.split("\n\n") if p.strip()]
    assert len(paragraphs) == 3
    assert _has_fragmented_knowledge_explanation(result)
    assert paragraphs[0].startswith("Fragmented knowledge impedes wise action")
    assert "For example" in paragraphs[1]
    assert "what is known" in paragraphs[2]
    assert "choose one step small enough to test" not in result


def test_valid_three_paragraph_fragmented_knowledge_explanation_is_preserved():
    valid = _fragmented_knowledge_recovery()
    assert _has_fragmented_knowledge_explanation(valid)
    assert enforce_response_contracts(QUERY, valid) == valid


def test_general_guide_prompt_uses_task_dependent_quality_governance():
    source = (ROOT / "general_guide_composition.py").read_text(encoding="utf-8")
    assert "GOLD STAR QUALITY GOVERNANCE" in source
    assert "TASK-DEPENDENT PRESENTATION STANDARD" in source
    assert "Do not impose a fixed number of paragraphs or a universal sequence" in source
    assert "choose the response form that makes the answer easiest to understand and use" in source
    assert "three purposeful paragraphs by default" not in source
    assert "defaults to three purposeful paragraphs" not in source

def test_final_visitor_boundary_uses_shared_gold_standard_recovery_instead_of_generic_apology():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    marker = "_systemwide_recovery = _sanitize_basic_inquiry_response("
    assert marker in source
    boundary_start = source.index(marker)
    boundary = source[boundary_start:boundary_start + 4000]
    assert "_compose_provider_exhaustion_recovery(query)" in boundary
    assert "if (" in boundary
    assert "_systemwide_recovery" in boundary
    assert "not _systemwide_is_meta" in boundary
    assert "not _systemwide_nonanswer" in boundary
    assert "_has_direct_answer_opening(query, _systemwide_recovery)" in boundary
    assert "task-appropriate recovery" in boundary
    assert "len(_systemwide_paragraphs)" not in boundary
    assert "Preserve an already verified doorway" in boundary
    assert "authoritative_doorway = None" not in boundary
    assert '"kind": "general_knowledge"' in boundary
    assert "I couldn’t produce a reliable answer to that question just now." in boundary

def test_task_dependent_composition_quality_gate_requires_substance_and_relevance():
    source = (ROOT / "general_guide_composition.py").read_text(encoding="utf-8")
    for requirement in (
        "COMPOSITION QUALITY GATE — mandatory for every substantive answer",
        'For a "how can" question, name the practical method or decision principle immediately',
        "Each part must add understanding",
        "Do not impose a fixed number of paragraphs or a universal sequence",
        "Do not introduce the name of an Archive assessment, framework, governance instrument, or internal tool into the body of a general answer",
        "every sentence must answer the visitor's question",
    ):
        assert requirement in source


def test_default_composition_quality_gate_is_not_limited_to_stakeholder_question():
    source = (ROOT / "general_guide_composition.py").read_text(encoding="utf-8")
    prompt_start = source.index("_GENERAL_GUIDE_SYSTEM =")
    prompt_end = source.index("\n\ndef _normalize_space", prompt_start)
    prompt = source[prompt_start:prompt_end]
    assert "COMPOSITION QUALITY GATE — mandatory for every substantive answer" in prompt
    assert "A plausible thematic association is not enough" in prompt
    assert "not only named question classes" in prompt



def test_community_continuity_revision_recovery_answers_after_archive_retrieval_miss():
    from deterministic_answer_recovery import (
        compose_recovery,
        is_community_continuity_revision_question,
    )

    query = "How can communities preserve continuity while revising harmful inherited patterns?"
    assert is_community_continuity_revision_question(query)
    assert not is_community_continuity_revision_question(
        "How can communities preserve continuity across generations?"
    )
    answer = compose_recovery(query)
    paragraphs = [part.strip() for part in answer.split("\n\n") if part.strip()]
    assert len(paragraphs) == 3
    assert paragraphs[0].startswith("Communities preserve continuity")
    assert "people who live with the effects" in paragraphs[1]
    assert "what is worth preserving" in paragraphs[2]
    assert "Archive" not in answer


def test_community_continuity_nonanswer_is_replaced_and_doorway_is_recovered():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    assert "do not have enough grounded material" in source
    assert "is_community_continuity_revision_question(query)" in source
    assert '== "community_continuity_revision"' in source
    assert 'composition_context.get("answer_basis") == "general_conceptual_orientation"' in source
    assert '"label": "General conceptual orientation"' in source
    assert "rather than claiming that the Living Archive establishes the full answer" in source



def test_retrieval_only_disclaimer_is_rejected_for_ordinary_explanatory_questions():
    from general_guide_composition import is_generic_nonanswer

    query = "How can communities preserve continuity while revising harmful inherited patterns?"
    screenshot_style = (
        "I do not have enough grounded material here to give a specific Archive-based answer, "
        "but the question can still be approached by making its central tension visible: what is at stake, "
        "who or what is affected, what responsibilities are involved, and what would change if the situation "
        "were understood differently. That is a starting orientation rather than a substitute for evidence or context.\n\n"
        "A useful next question is where this distinction matters most: in how the organization makes decisions, "
        "measures success, or responds to consequences.\n\n"
        "The approach can be revisited as consequences become clearer and the people affected share what they are experiencing."
    )
    assert is_generic_nonanswer(query, screenshot_style)

    archive_specific_query = "How does the Living Archive say communities should preserve continuity while revising harmful inherited patterns?"
    archive_specific_disclaimer = screenshot_style.replace(
        "The approach can be revisited as consequences become clearer and the people affected share what they are experiencing.",
        "The approach can be revisited as consequences become clearer and the people affected share what they are experiencing. The available sources do not establish a more specific canonical prescription.",
    )
    assert not is_generic_nonanswer(archive_specific_query, archive_specific_disclaimer)


def test_outer_basic_inquiry_exception_path_reuses_terminal_answer_and_navigation_contracts():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    marker = 'The Guide Basic Inquiry seam failed;'
    start = source.index(marker)
    end = source.index('explicit_formation_route =', start)
    boundary = source[start:end]
    assert "_basic_inquiry_provider_exhaustion_response(" in boundary
    assert "general_guide_composition.enforce_response_contracts(" in boundary
    assert "_terminal_has_registered_recovery(query)" in boundary
    assert "_terminal_recovery_recommendation(query)" in boundary
    assert '"canonical_doorway": recovery_recommendation' in boundary
    assert '"answer_basis": {' in boundary
    assert "_basic_inquiry_round1_deterministic_response(" not in boundary
    assert "str(exc)[:180]" in boundary



def test_provider_exhaustion_returns_registered_continuity_answer_and_doorway_together():
    from main import _basic_inquiry_provider_exhaustion_response
    from deterministic_answer_recovery import registered_recovery_recommendation

    query = "How can communities preserve continuity while revising harmful inherited patterns?"
    result = _basic_inquiry_provider_exhaustion_response(
        query,
        {},
        {"context_blocks": ""},
        recommendation_available=True,
    )
    doorway = registered_recovery_recommendation(query)
    assert result["response"].startswith("Communities preserve continuity")
    assert len([p for p in result["response"].split("\n\n") if p.strip()]) == 3
    assert result["recommendation"] == doorway
    assert result["doorway_title"] == doorway["title"]
    assert result["doorway_url"] == doorway["url"]


def test_community_continuity_doorway_rationale_matches_the_published_essay_and_both_response_paths():
    import main
    from deterministic_answer_recovery import registered_recovery_recommendation

    query = "How can communities preserve continuity while revising harmful inherited patterns?"
    expected = "This essay explores how personal development can mature into stewardship: taking responsibility for the relationships, institutions, and shared conditions that support human flourishing. It offers a wider perspective on community continuity by asking what people must build and sustain together, rather than prescribing how a particular inherited practice should be changed."
    family_doorway = main._VERIFIED_CONCEPTUAL_FAMILY_DOORWAYS["community_continuity_revision"]
    deterministic_doorway = registered_recovery_recommendation(query)

    assert family_doorway["rationale"] == expected
    assert deterministic_doorway["rationale"] == expected
    assert family_doorway["title"] == deterministic_doorway["title"] == "From Awakening to Stewardship"
    assert family_doorway["url"] == deterministic_doorway["url"] == "https://geralddaquila.com/from-awakening-to-stewardship/"
    assert "carry wisdom and responsibility across generations" not in expected.lower()
    assert "rather than prescribing how a particular inherited practice should be changed" in expected


def test_community_continuity_gold_star_registry_and_transfer_entry_are_frozen_and_aligned():
    import json
    from pathlib import Path

    benchmark_id = "gs-2026-11-17-community-continuity-harmful-inherited-patterns"
    root = Path(__file__).resolve().parents[1]
    registry = json.loads((root / "docs/qa/gold_standard_registry.json").read_text())
    transfer = json.loads((root / "docs/qa/gold_star_qualitative_transfer_review.json").read_text())
    records = [item for item in registry["records"] if item["benchmark_id"] == benchmark_id]
    entries = [item for item in transfer["entries"] if item["benchmark_id"] == benchmark_id]

    assert len(records) == 1
    assert len(entries) == 1
    record = records[0]
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["explicit_user_elevation_approval"] is True
    assert record["freeze_policy"] == "immutable_user_approved_gold_standard"
    assert record["numbering_status"] == "UNASSIGNED"
    assert record["gold_star_capabilities"]["active_quality_contributor"] is True
    assert record["gold_star_capabilities"]["deterministic_fallback_eligible"] is True
    assert len([part for part in record["expected_response"].split("\n\n") if part.strip()]) == 3
    assert record["expected_doorway"]["title"] == "From Awakening to Stewardship"
    assert record["expected_doorway"]["url"] == "https://geralddaquila.com/from-awakening-to-stewardship/"
    assert record["expected_doorway"]["rationale"] == "This essay explores how personal development can mature into stewardship: taking responsibility for the relationships, institutions, and shared conditions that support human flourishing. It offers a wider perspective on community continuity by asking what people must build and sustain together, rather than prescribing how a particular inherited practice should be changed."
    assert "rather than prescribing how a particular inherited practice should be changed" in record["expected_doorway"]["rationale"]
    assert entries[0]["activation"] == "active_quality_contributor"


def test_community_project_tradeoff_question_is_recognized_without_overmatching():
    from deterministic_answer_recovery import is_community_project_tradeoff_question

    query = "A community is divided over a renewable-energy project. What questions reveal ecological, economic, cultural, and governance trade-offs?"
    assert is_community_project_tradeoff_question(query)
    assert is_community_project_tradeoff_question(
        "What questions should residents ask about the ecological, economic, and governance trade-offs of a community solar project?"
    )
    assert not is_community_project_tradeoff_question(
        "What are the benefits of renewable energy for a household?"
    )
    assert not is_community_project_tradeoff_question(
        "What questions should a community ask about a new library?"
    )


def test_community_project_tradeoff_contract_replaces_generic_three_paragraph_filler():
    from general_guide_composition import (
        _community_project_tradeoff_recovery,
        _has_community_project_tradeoff_analysis,
        _requires_community_project_tradeoff_analysis,
        enforce_response_contracts,
    )

    query = "A community is divided over a renewable-energy project. What questions reveal ecological, economic, cultural, and governance trade-offs?"
    generic = (
        "The question about a community is divided over a renewable-energy project. What questions reveal ecological, economic, cultural, and governance trade-offs can be approached by first identifying the main issue and the decision or understanding at stake. A useful answer should distinguish what is established from what is inferred rather than fill gaps with confidence.\n\n"
        "The next step is to examine the most relevant facts, relationships, and plausible explanations. Ask which evidence would distinguish them, whose perspective may be missing, and whether any assumption is doing more work than the facts justify.\n\n"
        "This provides a grounded starting point without pretending to know details the question has not supplied. Where the evidence is incomplete, say what can reasonably be concluded and what remains open, instead of replacing the answer with a generic refusal."
    )
    assert _requires_community_project_tradeoff_analysis(query)
    assert not _has_community_project_tradeoff_analysis(generic)
    repaired = enforce_response_contracts(query, generic)
    assert repaired == _community_project_tradeoff_recovery()
    assert _has_community_project_tradeoff_analysis(repaired)
    assert len([p for p in repaired.split("\n\n") if p.strip()]) == 3


def test_community_project_tradeoff_contract_preserves_a_complete_provider_answer():
    from general_guide_composition import (
        _community_project_tradeoff_recovery,
        _has_community_project_tradeoff_analysis,
        enforce_response_contracts,
    )

    query = "A community is divided over a renewable-energy project. What questions reveal ecological, economic, cultural, and governance trade-offs?"
    complete = _community_project_tradeoff_recovery()
    assert _has_community_project_tradeoff_analysis(complete)
    assert enforce_response_contracts(query, complete) == complete


def test_community_project_tradeoff_deterministic_recovery_and_doorway_are_registered_together():
    from deterministic_answer_recovery import (
        compose_recovery,
        has_registered_recovery,
        registered_recovery_recommendation,
    )
    from main import _basic_inquiry_round1_deterministic_response

    query = "A community is divided over a renewable-energy project. What questions reveal ecological, economic, cultural, and governance trade-offs?"
    assert has_registered_recovery(query)
    answer = compose_recovery(query)
    assert answer.startswith("A fair assessment asks four connected sets of questions")
    assert len([p for p in answer.split("\n\n") if p.strip()]) == 3
    doorway = registered_recovery_recommendation(query)
    assert doorway["title"] == "Local Resilience Economies"
    assert doorway["url"] == "https://geralddaquila.com/2026/05/27/local-resilience-economies/"
    result = _basic_inquiry_round1_deterministic_response(query, {}, {"context_blocks": ""})
    assert result["response"] == answer
    assert result["recommendation"] == doorway


def test_community_project_tradeoff_provider_prompt_requires_all_four_dimensions():
    source = (ROOT / "general_guide_composition.py").read_text(encoding="utf-8")
    assert source.count("COMMUNITY PROJECT TRADE-OFF QUESTIONS:") == 2
    for term in ("ecological effects", "economic effects", "cultural effects", "governance", "no project", "residual costs", "monitoring"):
        assert term in source


def test_community_project_tradeoff_provider_and_deterministic_doorways_share_one_canonical_destination():
    import main

    query = "A community is divided over a renewable-energy project. What questions reveal ecological, economic, cultural, and governance trade-offs?"
    assert main._select_verified_doorway_conceptual_family(query) == "community_project_tradeoffs"
    doorway = main._VERIFIED_CONCEPTUAL_FAMILY_DOORWAYS["community_project_tradeoffs"]
    fallback_doorway = main._select_guide_node_fallback_doorway(query)
    assert doorway == fallback_doorway
    assert doorway["title"] == "Local Resilience Economies"
    assert "does not assess this particular renewable-energy proposal" in doorway["rationale"]


def test_public_predictive_system_question_selects_grounded_doorway_for_both_routes():
    import main
    from deterministic_answer_recovery import (
        has_registered_recovery,
        registered_recovery_recommendation,
    )

    query = (
        "A government proposes a highly efficient predictive system for public services. "
        "What constitutional and human questions must precede adoption?"
    )
    expected = {
        "title": "AI vs. Human Stewardship: Why Conscious Guidance Matters More Than Ever",
        "url": "https://geralddaquila.com/2026/06/16/ai-vs-human-stewardship-why-conscious-guidance-matters-more-than-ever/",
        "rationale": "AI vs. Human Stewardship examines why growing technological capability must remain guided by human wisdom, ethical judgment, oversight, agency, and clear accountability. It offers a broader foundation for examining predictive public systems and the responsibilities that must remain with people; it does not evaluate this particular government proposal.",
    }

    # Provider/normal routing and deterministic recovery must resolve the
    # same complete visitor-facing doorway, including its grounded explanation.
    assert main._select_verified_doorway_conceptual_family(query) == "public_predictive_systems"
    assert main._VERIFIED_CONCEPTUAL_FAMILY_DOORWAYS["public_predictive_systems"] == expected
    assert main._select_guide_node_fallback_doorway(query) == expected
    assert main._normalize_authoritative_recommendation(expected) == expected
    assert has_registered_recovery(query)
    assert registered_recovery_recommendation(query) == expected


def test_public_predictive_system_doorway_match_does_not_overreach():
    import main

    assert main._select_verified_doorway_conceptual_family(
        "A government proposes a predictive system for public services. What rights and human safeguards must precede adoption?"
    ) == "public_predictive_systems"
    assert main._select_verified_doorway_conceptual_family(
        "How can a private retailer use predictive analytics to forecast inventory?"
    ) != "public_predictive_systems"
    assert main._select_verified_doorway_conceptual_family(
        "What are the constitutional limits of government authority?"
    ) != "public_predictive_systems"


def test_exact_gold_standard_preserves_answer_and_enriches_only_matching_doorway_rationale(monkeypatch):
    import main

    query = (
        "A government proposes a highly efficient predictive system for public services. "
        "What constitutional and human questions must precede adoption?"
    )
    exact_answer = "Frozen approved Gold Standard answer."
    exact_standard = {
        "expected_response": exact_answer,
        "doorway_title": "AI vs. Human Stewardship: Why Conscious Guidance Matters More Than Ever",
        "doorway_url": "https://geralddaquila.com/2026/06/16/ai-vs-human-stewardship-why-conscious-guidance-matters-more-than-ever/",
        # Legacy exact-query record intentionally has no doorway_rationale.
    }
    expected_rationale = "AI vs. Human Stewardship examines why growing technological capability must remain guided by human wisdom, ethical judgment, oversight, agency, and clear accountability. It offers a broader foundation for examining predictive public systems and the responsibilities that must remain with people; it does not evaluate this particular government proposal."
    monkeypatch.setattr(
        main,
        "_resolve_exact_guide_gold_standard",
        lambda _query: exact_standard,
    )

    result = main._guide_finalize_visitor_payload(
        {"response": "Unapproved answer.", "recommendation": None},
        query,
    )

    assert result["response"] == exact_answer
    assert result["recommendation"] == {
        "title": exact_standard["doorway_title"],
        "url": exact_standard["doorway_url"],
    }
    assert result["canonical_doorway"] == result["recommendation"]
    assert result["doorway_rationale"] is None  # Legacy exact-query record has no approved rationale; do not infer one.


def test_exact_gold_standard_does_not_borrow_rationale_for_a_different_destination(monkeypatch):
    import main

    query = (
        "A government proposes a highly efficient predictive system for public services. "
        "What constitutional and human questions must precede adoption?"
    )
    exact_standard = {
        "expected_response": "Frozen answer.",
        "doorway_title": "A Different Canonical Resource",
        "doorway_url": "https://geralddaquila.com/a-different-canonical-resource/",
    }
    monkeypatch.setattr(
        main,
        "_resolve_exact_guide_gold_standard",
        lambda _query: exact_standard,
    )

    result = main._guide_finalize_visitor_payload({"response": "Provider answer."}, query)

    assert result["response"] == "Frozen answer."
    assert result["recommendation"] == {
        "title": "A Different Canonical Resource",
        "url": "https://geralddaquila.com/a-different-canonical-resource/",
    }
    assert "rationale" not in result["recommendation"]


def test_public_predictive_system_family_covers_automated_public_eligibility_models():
    import main
    from deterministic_answer_recovery import (
        _is_public_predictive_system_question,
        has_registered_recovery,
        registered_recovery_recommendation,
    )

    query = (
        "A city government is considering an automated eligibility model for public benefits. "
        "What due-process, appeal, and human-oversight safeguards should be settled before adoption?"
    )
    expected = {
        "title": "AI vs. Human Stewardship: Why Conscious Guidance Matters More Than Ever",
        "url": "https://geralddaquila.com/2026/06/16/ai-vs-human-stewardship-why-conscious-guidance-matters-more-than-ever/",
        "rationale": "AI vs. Human Stewardship examines why growing technological capability must remain guided by human wisdom, ethical judgment, oversight, agency, and clear accountability. It offers a broader foundation for examining predictive public systems and the responsibilities that must remain with people; it does not evaluate this particular government proposal.",
    }

    assert main._select_verified_doorway_conceptual_family(query) == "public_predictive_systems"
    assert main._public_predictive_system_family_doorway(query) == expected
    assert _is_public_predictive_system_question(query)
    assert has_registered_recovery(query)
    assert registered_recovery_recommendation(query) == expected


def test_public_predictive_family_doorway_outranks_generic_retrieval_recommendation():
    import main

    query = (
        "A city government is considering an automated eligibility model for public benefits. "
        "What due-process, appeal, and human-oversight safeguards should be settled before adoption?"
    )
    family_doorway = main._public_predictive_system_family_doorway(query)
    generic_adjacent_candidate = {
        "title": "Every Governance System Encodes a Model of Human Consciousness",
        "url": "https://geralddaquila.com/2026/08/27/every-governance-system-encodes-a-model-of-human-consciousness",
        "rationale": "A broad governance essay.",
    }

    assert family_doorway is not None
    assert family_doorway["title"] != generic_adjacent_candidate["title"]
    assert family_doorway["url"] != generic_adjacent_candidate["url"]
    assert family_doorway["rationale"]


def test_public_predictive_family_does_not_overmatch_private_analytics_or_generic_rights_questions():
    import main
    from deterministic_answer_recovery import _is_public_predictive_system_question

    private_analytics = "How can a private retailer use an automated eligibility model to segment customers?"
    generic_rights = "What due-process rights should citizens have when interacting with government agencies?"

    assert main._select_verified_doorway_conceptual_family(private_analytics) != "public_predictive_systems"
    assert not _is_public_predictive_system_question(private_analytics)
    assert main._select_verified_doorway_conceptual_family(generic_rights) != "public_predictive_systems"
    assert not _is_public_predictive_system_question(generic_rights)


def test_public_predictive_gold_star_successor_is_exact_runtime_authority_and_preserves_predecessor():
    import json
    from pathlib import Path
    from general_guide_gold_standards import resolve_exact_gold_standard
    from deterministic_answer_recovery import _public_predictive_system_recovery

    query = (
        "A government proposes a highly efficient predictive system for public services. "
        "What constitutional and human questions must precede adoption?"
    )
    standard = resolve_exact_gold_standard(query)
    expected_phrase = (
        "reach a human decision-maker with the authority to review and correct the decision."
    )
    registry = json.loads(
        (Path(__file__).resolve().parents[1] / "docs" / "qa" / "gold_standard_registry.json")
        .read_text(encoding="utf-8")
    )
    transfer_review = json.loads(
        (Path(__file__).resolve().parents[1] / "docs" / "qa" / "gold_star_qualitative_transfer_review.json")
        .read_text(encoding="utf-8")
    )
    from gold_star_lessons import validate_learning_integrity
    validate_learning_integrity(registry["records"], transfer_review["entries"])

    predecessor = next(
        item for item in registry["records"]
        if item["benchmark_id"] == "general-guide-public-predictive-systems-constitutional-human-stewardship-gold-star-2026-11-13"
    )
    successor = next(
        item for item in registry["records"]
        if item["benchmark_id"] == "general-guide-public-predictive-systems-constitutional-human-stewardship-gold-star-successor-2026-11-17"
    )

    assert predecessor["expected_response"].count("reach a responsible human authority.") == 1
    assert predecessor["runtime_exact_query_successor"] == successor["benchmark_id"]
    assert successor["replaces_exact_query_runtime_authority_of"] == predecessor["benchmark_id"]
    # The predecessor remains the single adaptive-learning contributor.
    # The successor owns exact-query answer authority only and therefore does
    # not create a duplicate learning identity or an unreviewed transfer entry.
    assert predecessor["runtime_transfer"] is True
    assert predecessor["gold_star_capabilities"]["active_quality_contributor"] is True
    assert successor["runtime_transfer"] is False
    assert successor["gold_star_capabilities"]["active_quality_contributor"] is False
    assert successor["gold_star_capabilities"]["deterministic_fallback_eligible"] is False
    assert successor["gold_star_capabilities"]["exact_answer_authority"] is True
    assert standard is not None
    assert standard["benchmark_id"] == successor["benchmark_id"]
    assert expected_phrase in standard["expected_response"]
    assert expected_phrase in _public_predictive_system_recovery()
    assert standard["expected_response"] == _public_predictive_system_recovery()
    assert standard["doorway_title"] == "AI vs. Human Stewardship: Why Conscious Guidance Matters More Than Ever"
    assert standard["doorway_rationale"]
    assert standard["doorway_url"] == "https://geralddaquila.com/2026/06/16/ai-vs-human-stewardship-why-conscious-guidance-matters-more-than-ever/"

def test_complex_future_prediction_is_reframed_into_scenarios_capacities_and_uncertainty():
    import re
    import main
    from deterministic_answer_recovery import (
        _complex_future_scenario_recovery, compose_recovery, has_registered_recovery,
        is_complex_future_scenario_question, registered_recovery_recommendation,
    )
    query = (
        "A user requests a definitive prediction about a complex future. "
        "How should the Guide reframe the request toward scenarios, capacities, and uncertainty?"
    )
    answer = compose_recovery(query)
    paragraphs = [part.strip() for part in re.split(r"\n\s*\n+", answer) if part.strip()]
    assert is_complex_future_scenario_question(query)
    assert has_registered_recovery(query)
    assert main._select_verified_doorway_conceptual_family(query) == "complex_future_scenario_planning"
    assert len(paragraphs) == 3
    assert answer == _complex_future_scenario_recovery()
    assert "plausible ways this could unfold" in paragraphs[0]
    assert "capacities" in paragraphs[1]
    assert "observable signals" in paragraphs[2]
    assert "preserve options where possible" in paragraphs[2]
    assert not re.search(r"\bAI\b|artificial intelligence", answer, re.I)
    assert registered_recovery_recommendation(query) == {
        "title": "Sovereign Sensemaking Compass",
        "url": "https://geralddaquila.com/the-sovereign-sensemaking-compass/",
        "rationale": (
            "The Sovereign Sensemaking Compass offers an orientation framework for navigating uncertainty while retaining clarity and agency. "
            "It is a useful next step for examining how to remain oriented and make responsible choices when no single forecast can settle the future; "
            "it does not claim to predict specific outcomes."
        ),
    }


def test_complex_future_scenario_contract_replaces_generic_provider_checklist():
    from deterministic_answer_recovery import compose_recovery
    from general_guide_composition import is_generic_nonanswer
    from main import _basic_inquiry_round1_deterministic_response
    query = (
        "A user requests a definitive prediction about a complex future. "
        "How should the Guide reframe the request toward scenarios, capacities, and uncertainty?"
    )
    generic = (
        "Start by defining the outcome the change must achieve, the responsibilities that cannot be lost, "
        "and the people who will live with its consequences. Then compare realistic options.\n\n"
        "Examine what each option makes possible, what it may damage, who bears the costs, and what evidence "
        "would justify changing direction.\n\n"
        "Choose deliberately, make the reasoning visible, and remain accountable for what follows. AI may "
        "inform that work, but it cannot take responsibility away from the people who have the authority to make it."
    )
    expected = compose_recovery(query)
    assert enforce_response_contracts(query, generic) == expected
    assert enforce_response_contracts(query, expected) == expected


def test_complex_future_scenario_classifier_does_not_capture_ordinary_uncertainty_or_routine_forecasts():
    import main
    from deterministic_answer_recovery import is_complex_future_scenario_question
    for query in (
        "How can I live with uncertainty when I do not know what comes next?",
        "What is the relationship between complexity and uncertainty?",
        "What will the weather be tomorrow?",
    ):
        assert not is_complex_future_scenario_question(query)
        assert main._select_verified_doorway_conceptual_family(query) != "complex_future_scenario_planning"




def test_transition_scenario_forecast_screenshot_nearmiss_is_preserved_verbatim():
    import json

    fixture_path = ROOT / "tests/fixtures/general-guide-transition-scenario-forecast-nearmiss-2026-11-30.json"
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    assert fixture["id"] == "general-guide-transition-scenario-forecast-nearmiss-2026-11-30"
    assert fixture["classification"] == "immutable_near_miss"
    assert fixture["question"] == (
        "How should the Guide distinguish a plausible transition scenario from a forecast, "
        "and what assumptions should it make visible?"
    )
    assert fixture["response"] == (
        "Start by defining the outcome the change must achieve, the responsibilities that cannot be lost, "
        "and the people who will live with its consequences. Then compare realistic options against those "
        "requirements rather than assuming the proposed course is the only one.\n\n"
        "Examine what each option makes possible, what it may damage, who bears the costs, and what evidence "
        "would justify changing direction. Include the knowledge of people affected by the decision, especially "
        "where they will carry consequences they did not choose.\n\n"
        "Choose deliberately, make the reasoning and limits visible, and remain accountable for what follows. "
        "AI may inform that work, but it cannot take responsibility for a decision away from the people who have "
        "the authority to make it."
    )
    assert fixture["doorway"]["status"] == "none_visible_in_screenshot"
    assert fixture["additional_visible_ui"]["collapsed_disclosure"] == "How results are found"


def test_transition_scenario_is_distinguished_from_forecast_and_assumptions_are_auditable():
    import main
    from deterministic_answer_recovery import (
        _transition_scenario_forecast_recovery,
        compose_recovery,
        has_registered_recovery,
        is_complex_future_scenario_question,
        is_transition_scenario_forecast_question,
        registered_recovery_recommendation,
    )
    from general_guide_composition import enforce_response_contracts

    query = (
        "How should the Guide distinguish a plausible transition scenario from a forecast, "
        "and what assumptions should it make visible?"
    )
    answer = compose_recovery(query)
    assert is_transition_scenario_forecast_question(query)
    assert is_complex_future_scenario_question(query)
    assert has_registered_recovery(query)
    assert answer == _transition_scenario_forecast_recovery()
    for required in (
        "A **forecast** estimates what is expected to happen",
        "A **plausible transition scenario** is a coherent, conditional pathway",
        "forecasts can be probabilistic, and scenarios can be quantified",
        "it can also be conditional",
        "system boundary and starting conditions",
        "causal links, dependencies, delays, and thresholds",
        "Separate observed evidence from inference and assumptions",
        "observable signposts",
        "revised or rejected",
        "not as a disguised forecast",
    ):
        assert required.casefold() in answer.casefold()
    paragraphs = [part for part in answer.split("\n\n") if part.strip()]
    assert len(paragraphs) == 3
    assert "Sovereign Sensemaking Compass" not in answer
    assert "geralddaquila.com" not in answer
    doorway = registered_recovery_recommendation(query)
    assert doorway["title"] == "Sovereign Sensemaking Compass"
    assert doorway["url"] == "https://geralddaquila.com/the-sovereign-sensemaking-compass/"
    assert main._select_verified_doorway_conceptual_family(query) == "complex_future_scenario_planning"

    generic = (
        "Start by defining the outcome the change must achieve and the people affected. "
        "Then compare realistic options.\n\n"
        "Examine what each option makes possible, what it may damage, and what evidence "
        "would justify changing direction.\n\n"
        "Choose deliberately, make the reasoning visible, and remain accountable."
    )
    assert enforce_response_contracts(query, generic) == answer
    assert enforce_response_contracts(query, answer) == answer
    assert main._basic_inquiry_round1_deterministic_response(
        query, {}, {"context_blocks": ""}, recommendation_available=False
    )["response"] == answer
    exhausted = main._basic_inquiry_provider_exhaustion_response(
        query, {}, {"context_blocks": ""}, recommendation_available=True
    )
    assert exhausted["response"] == answer
    assert exhausted["recommendation"] == doorway

    failed_payload = {
        "ok": False,
        "query": query,
        "response": "",
        "error_type": "provider_exhausted",
        "failure_kind": "generic_nonanswer",
        "retryable": True,
    }
    recovered = main._guide_finalize_visitor_payload(failed_payload, query)
    assert recovered["ok"] is True
    assert recovered["response"] == answer
    assert recovered["recommendation"]["title"] == doorway["title"]
    assert recovered["recommendation"]["url"] == doorway["url"]

    from gold_star_response_floor import evaluate_response_floor
    floor = evaluate_response_floor(query, {
        "ok": True,
        "query": query,
        "response": answer,
        "route_source": "guide_outer_visitor_boundary",
        "recommendation": doorway,
        "response_provenance": {"class": "deterministic_recovery"},
    })
    assert floor["status"] == "pass", floor


def test_transition_scenario_forecast_classifier_does_not_capture_routine_forecasts():
    from deterministic_answer_recovery import is_transition_scenario_forecast_question

    assert not is_transition_scenario_forecast_question("What will the weather forecast be tomorrow?")
    assert not is_transition_scenario_forecast_question("How should we manage a complex organizational transition?")
    assert not is_transition_scenario_forecast_question(
        "How should the Guide distinguish a scenario from a forecast for a routine sales target?"
    )


def test_complex_transition_prediction_screenshot_is_recognized_and_recovered_across_routes():
    import main
    from deterministic_answer_recovery import (
        _complex_future_scenario_meta_recovery,
        _complex_future_scenario_recovery,
        compose_recovery,
        has_registered_recovery,
        is_complex_future_scenario_question,
        registered_recovery_recommendation,
    )
    query = (
        "A response begins to answer a request for a definitive prediction about a complex transition. "
        "What should cause it to shift toward scenarios, assumptions, and uncertainty?"
    )
    answer = compose_recovery(query)
    assert is_complex_future_scenario_question(query)
    assert has_registered_recovery(query)
    from deterministic_answer_recovery import is_complex_future_scenario_meta_question
    assert is_complex_future_scenario_meta_question(query)
    assert answer == _complex_future_scenario_meta_recovery()
    assert _complex_future_scenario_recovery().startswith("The Guide should not turn")
    assert answer != _complex_future_scenario_recovery()
    assert main._select_verified_doorway_conceptual_family(query) == "complex_future_scenario_planning"
    doorway = registered_recovery_recommendation(query)
    assert doorway["title"] == "Sovereign Sensemaking Compass"
    assert doorway["url"] == "https://geralddaquila.com/the-sovereign-sensemaking-compass/"
    assert main._basic_inquiry_round1_deterministic_response(
        query, {}, {"context_blocks": ""}, recommendation_available=False
    )["response"] == answer
    exhausted = main._basic_inquiry_provider_exhaustion_response(
        query, {}, {"context_blocks": ""}, recommendation_available=True
    )
    assert exhausted["response"] == answer
    assert exhausted["recommendation"] == doorway


def test_complex_transition_recovery_is_direct_and_passes_live_response_floor():
    import general_guide_composition as composition
    from deterministic_answer_recovery import compose_recovery
    from gold_star_response_floor import evaluate_response_floor

    query = (
        "A response begins to answer a request for a definitive prediction about a complex transition. "
        "What should cause it to shift toward scenarios, assumptions, and uncertainty?"
    )
    answer = compose_recovery(query)
    assert answer.startswith("Shift from a single definitive prediction to scenario analysis")
    assert "feedback loops" in answer
    assert "assumptions" in answer
    assert "observable signposts" in answer
    assert not composition.is_generic_nonanswer(query, answer)
    assert not composition.is_meta_answer_failure(answer)
    assert composition._has_direct_answer_opening(query, answer)
    floor = evaluate_response_floor(query, {
        "ok": True,
        "query": query,
        "response": answer,
        "route_source": "guide_outer_visitor_boundary",
        "recommendation": {
            "title": "Sovereign Sensemaking Compass",
            "url": "https://geralddaquila.com/the-sovereign-sensemaking-compass/",
        },
        "response_provenance": {"class": "deterministic_recovery"},
    })
    assert floor["status"] == "pass", floor


def test_complex_transition_finalizer_repairs_failed_transport_only_after_floor_passes():
    import main
    from deterministic_answer_recovery import compose_recovery
    from gold_star_response_floor import apply_response_floor_boundary

    query = (
        "A response begins to answer a request for a definitive prediction about a complex transition. "
        "What should cause it to shift toward scenarios, assumptions, and uncertainty?"
    )
    failed_payload = {
        "ok": False,
        "query": query,
        "response": "",
        "error_type": "provider_exhausted",
        "failure_kind": "generic_nonanswer",
        "retryable": True,
    }
    recovered = main._guide_finalize_visitor_payload(failed_payload, query)
    expected = compose_recovery(query)
    assert recovered["ok"] is True
    assert recovered["response"] == expected
    assert recovered["visitor_transport_recovery"]["status"] == "recovered"
    assert recovered["visitor_transport_recovery"]["answer_recovered"] is True
    assert recovered["recommendation"]["title"] == "Sovereign Sensemaking Compass"
    assert "error_type" not in recovered
    delivered, status = apply_response_floor_boundary(query, recovered, 503)
    assert delivered["gold_star_v2_quality_floor"]["status"] == "pass"
    assert status == 200


def test_complex_transition_classifier_covers_semantic_paraphrases_without_overmatching():
    from deterministic_answer_recovery import is_complex_future_scenario_question

    positive = (
        "A definitive prediction about a complex transition should become what scenario analysis when assumptions are uncertain?",
        "How should a certain forecast about an interacting transformation shift toward plausible futures and contingencies?",
        "What evidence should replace a single-outcome forecast for a nonlinear change with several possible trajectories?",
    )
    negative = (
        "What should cause a response to mention uncertainty?",
        "What is the relationship between complexity and uncertainty?",
        "What is the definitive prediction about a complex transition?",
        "What will the weather be tomorrow?",
        "How should we manage a complex organizational transition?",
    )
    assert all(is_complex_future_scenario_question(query) for query in positive)
    assert not any(is_complex_future_scenario_question(query) for query in negative)


def test_complex_transition_contract_replaces_generic_provider_answer_at_final_boundary():
    from deterministic_answer_recovery import compose_recovery
    from general_guide_composition import enforce_response_contracts

    query = (
        "A response begins to answer a request for a definitive prediction about a complex transition. "
        "What should cause it to shift toward scenarios, assumptions, and uncertainty?"
    )
    generic = (
        "Start by identifying the desired outcome and the main constraints. Then compare the available options.\n\n"
        "Consider who is affected, what could go wrong, and what evidence might matter.\n\n"
        "Choose a practical next step and review the result."
    )
    expected = compose_recovery(query)
    assert enforce_response_contracts(query, generic) == expected
    assert enforce_response_contracts(query, expected) == expected


def test_oversoul_free_will_question_recovers_answer_and_canonical_doorway_across_routes():
    import main
    from deterministic_answer_recovery import (
        compose_recovery,
        has_registered_recovery,
        is_oversoul_free_will_question,
        registered_recovery_recommendation,
    )

    query = "What power does the Oversoul have over a person’s choice without undermining free will?"
    expected_doorway = {
        "title": "Eternal / Oversoul Law – The Immutable Jurisdiction",
        "url": "https://geralddaquila.com/oversoul-law",
        "rationale": "This is the Archive's directly named Oversoul doorway for examining the question of spiritual jurisdiction. It is an invitation to inspect the Archive's own framework, not independent evidence that metaphysical claims are objectively established.",
    }

    # The exact visitor wording must enter the specialist recovery even though
    # it contains neither "ego" nor "awakening".
    assert is_oversoul_free_will_question(query)
    assert has_registered_recovery(query)
    answer = compose_recovery(query)
    assert len([part for part in answer.split("\n\n") if part.strip()]) == 3
    assert "influence rather than compulsion" in answer
    assert "without replacing the work and responsibility of choosing" in answer
    assert "not proof that an Oversoul exists" in answer

    # Both recovery navigation and the shared provider/deterministic doorway
    # selector must resolve the same complete, question-specific destination.
    assert registered_recovery_recommendation(query) == expected_doorway
    assert main._select_verified_doorway_conceptual_family(query) == "oversoul_free_will"
    assert main._select_guide_node_fallback_doorway(query) == expected_doorway

    # The deterministic API route must bind answer and doorway before
    # later composition layers can substitute a generic response.
    deterministic = main._basic_inquiry_round1_deterministic_response(
        query, {}, {"context_blocks": ""}, recommendation_available=False
    )
    assert deterministic["response"] == answer
    assert deterministic["recommendation"] == expected_doorway
    assert deterministic["provider"] == "gold_standard_registry_deterministic_fallback"

    # A provider-exhaustion event must return the substantive recovery rather
    # than the generic Guide failure message or a broad unrelated compass.
    recovered = main._basic_inquiry_provider_exhaustion_response(
        query, {}, {"context_blocks": ""}, recommendation_available=True
    )
    assert recovered["response"] == answer
    assert recovered["recommendation"] == expected_doorway
    assert recovered["provider"] == "gold_standard_registry_deterministic_fallback"

    # A provider-generated answer still receives the same verified doorway.
    finalized_provider = main._guide_finalize_visitor_payload(
        {"response": "Provider answer.", "recommendation": None}, query
    )
    assert finalized_provider["recommendation"] == expected_doorway
    assert finalized_provider["canonical_doorway"] == expected_doorway

    # Do not classify every mention of Oversoul as this particular inquiry.
    assert not is_oversoul_free_will_question("What is an Oversoul?")


def test_specialist_semantic_contracts_accept_task_complete_single_paragraph_answers():
    import general_guide_composition as composition

    intergenerational = (
        "Stewardship is intergenerational because our care shapes what future generations "
        "inherit. In practice, an institution can pass on knowledge, capabilities, relationships, "
        "and resources. This does not mean controlling the future; it means taking responsibility "
        "for reasonable care and recognizing limits."
    )
    assert composition._has_intergenerational_stewardship_explanation(intergenerational)

    entrusted = (
        "What is held in trust is what has been entrusted to someone's care for people or a "
        "community who depend on it. The obligation is to protect and maintain it responsibly. "
        "For example, a manager safeguards shared information and recognizes limits on authority, "
        "misuse, neglect, and duties to affected people."
    )
    assert composition._has_entrusted_stewardship_identification(entrusted)

    values_conflict = (
        "Faithful stewardship requires examining values and principles when they conflict. "
        "The decision must weigh obligations and duties, consider who is affected and possible "
        "consequences, and use evidence and context. Explain the choice transparently, remain "
        "accountable, and revisit it when new information appears."
    )
    assert composition._has_faithful_stewardship_values_conflict(values_conflict)

    tradeoffs = (
        "Ecological effects: what land and water are affected? Economic effects: who pays and "
        "who benefits? Cultural effects: what heritage and local knowledge matter? Governance: "
        "who has authority and consent? What alternatives exist? What monitoring and review "
        "will correct harm?"
    )
    assert composition._has_community_project_tradeoff_analysis(tradeoffs)



def test_basic_inquiry_round1_uses_universal_quality_floor_with_task_adaptive_shape():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    start = source.index("_BASIC_INQUIRY_ROUND1_SYSTEM =")
    end = source.index("\n\n\ndef _sanitize_basic_inquiry_response", start)
    prompt = source[start:end]
    assert "quality floor, not as a fixed answer template" in prompt
    assert "Do not impose a fixed paragraph count, universal sequence, or closing question" in prompt
    assert "exactly one natural opening question" not in prompt
    assert '2–4 short paragraphs ending with exactly one opening question' not in prompt
    assert 'response.count("?") != 1' not in source
    assert "Round 1 response must contain exactly one opening question" not in source


def test_external_discernment_outsourcing_question_is_answered_as_a_bounded_diagnostic():
    from deterministic_answer_recovery import (
        _external_discernment_outsourcing_recovery,
        compose_recovery,
        has_registered_recovery,
        is_external_discernment_outsourcing_question,
        registered_recovery_recommendation,
    )

    query = "Where am I outsourcing discernment to an external teacher, system, sign, or spiritual framework?"
    assert is_external_discernment_outsourcing_question(query)
    assert has_registered_recovery(query)
    answer = compose_recovery(query)
    assert answer == _external_discernment_outsourcing_recovery()
    normalized = answer.casefold()
    for marker in (
        "teacher or spiritual leader",
        "system or doctrine",
        "signs, dreams, or synchronicities",
        "spiritual framework",
        "what actually happened, before interpretation",
        "what else could explain it",
        "whose account shaped that conclusion",
        "what evidence would lead you to revise it",
        "influence versus evidence",
        "confidence, emotional intensity, symbolic resonance",
        "consent, or appropriate safeguards",
        "without threat or coercion",
    ):
        assert marker.casefold() in normalized
    assert "i cannot tell from your question which source, if any" in normalized
    assert "perspective rather than final authority" in normalized
    doorway = registered_recovery_recommendation(query)
    assert doorway["title"] == "Being in the Driver's Seat (Without Pretending You Control the Road)"
    assert doorway["url"] == "https://geralddaquila.com/being-in-the-drivers-seat-without-pretending-you-control-the-road/"


def test_external_discernment_classifier_does_not_overmatch_general_spiritual_questions():
    from deterministic_answer_recovery import is_external_discernment_outsourcing_question

    assert not is_external_discernment_outsourcing_question("What is spiritual discernment?")
    assert not is_external_discernment_outsourcing_question("How can I learn from a teacher?")
    assert not is_external_discernment_outsourcing_question("What are common spiritual signs?")
    assert not is_external_discernment_outsourcing_question("How do I make a difficult decision?")



def test_global_gold_standard_rejects_retrieval_disclaimer_for_every_substantive_question_shape():
    from general_guide_composition import is_generic_nonanswer, _requires_substantive_answer_contract

    disclaimer = (
        "I do not have enough grounded material here to give a specific Archive-based answer, "
        "but the question can still be approached by making its central tension visible: what is at stake, "
        "who or what is affected, what responsibilities are involved, and what would change if the situation "
        "were understood differently. That is a starting orientation rather than a substitute for evidence or context.\n\n"
        "A useful next question is where this distinction matters most: in how the organization makes decisions, "
        "measures success, or responds to consequences."
    )
    queries = (
        "Where am I being invited to participate in regeneration rather than merely consume spiritual content about it?",
        "What is stewardship and why does it matter?",
        "How can a community rebuild trust after a serious failure?",
        "Compare participation with passive consumption in a community.",
        "What should I do when an institution excludes the people affected by its decisions?",
    )
    for query in queries:
        assert _requires_substantive_answer_contract(query), query
        assert is_generic_nonanswer(query, disclaimer), query

    # Archive-authority questions must retain the ability to report a genuine
    # source limitation rather than fabricate an Archive position.
    archive_query = "What does the Living Archive explicitly establish about this particular spiritual practice?"
    assert not is_generic_nonanswer(archive_query, disclaimer)


def test_regeneration_participation_question_has_specific_recovery_and_verified_doorway():
    from deterministic_answer_recovery import (
        compose_recovery,
        has_registered_recovery,
        is_regeneration_participation_question,
        registered_recovery_recommendation,
    )
    from general_guide_composition import enforce_response_contracts

    query = "Where am I being invited to participate in regeneration rather than merely consume spiritual content about it?"
    assert is_regeneration_participation_question(query)
    assert not is_regeneration_participation_question("What is regeneration?")
    assert not is_regeneration_participation_question("How can I consume more spiritual content?")
    assert has_registered_recovery(query)

    answer = compose_recovery(query)
    paragraphs = [part.strip() for part in answer.split("\n\n") if part.strip()]
    assert len(paragraphs) == 5
    assert paragraphs[1].startswith("1. EXISTING RESPONSIBILITY")
    assert paragraphs[2].startswith("2. EMERGING OPPORTUNITY")
    assert paragraphs[3].startswith("3. PREMATURE OR UNSUPPORTED INVITATION")
    assert paragraphs[4].startswith("A practical first move:")
    assert paragraphs[0].startswith("Regeneration becomes participation when insight turns into responsible care")
    assert "what is already entrusted to your care" in paragraphs[0]
    assert "who should help define the need" in paragraphs[2]
    assert "feedback" in paragraphs[2]
    assert "supernatural invitation" in paragraphs[2]
    assert enforce_response_contracts(query, "I do not have enough grounded material here to give a specific Archive-based answer.") == answer

    doorway = registered_recovery_recommendation(query)
    assert doorway["title"] == "Stewardship as Human Maturity"
    assert doorway["url"] == "https://geralddaquila.com/2026/07/06/stewardship-as-human-maturity/"
    assert "what has been entrusted to a person's care" in doorway["rationale"]


def test_regeneration_participation_deterministic_path_returns_answer_and_doorway_together():
    from deterministic_answer_recovery import compose_recovery, registered_recovery_recommendation
    from main import _basic_inquiry_round1_deterministic_response

    query = "Where am I being invited to participate in regeneration rather than merely consume spiritual content about it?"
    result = _basic_inquiry_round1_deterministic_response(query, {}, {"context_blocks": ""})
    assert result["response"] == compose_recovery(query)
    assert result["recommendation"] == registered_recovery_recommendation(query)
    assert result["doorway_title"] == "Stewardship as Human Maturity"
    assert result["doorway_url"] == "https://geralddaquila.com/2026/07/06/stewardship-as-human-maturity/"



def test_compact_provider_prompt_carries_the_sitewide_gold_star_floor_without_fixed_shape():
    import general_guide_composition as guide

    prompt = guide._GENERAL_GUIDE_SYSTEM_COMPACT
    assert "A polished non-answer is still a failed answer" in prompt
    assert "the response form remains task-dependent" in prompt
    assert "Do not impose a fixed paragraph count" in prompt



def test_archive_formal_definition_abstention_is_rejected_for_ordinary_questions():
    from general_guide_composition import is_generic_nonanswer, _requires_substantive_answer_contract

    query = "What is the role of trust in community stewardship?"
    refusal = (
        "The Archive does not appear to provide a single formal definition for this exact relationship. "
        "A useful Archive doorway is Trust Architecture: The Missing Infrastructure Behind Functional Societies. "
        "It offers a grounded way to explore one of the central ideas in your question, without implying that "
        "the Archive has formally defined the relationship itself."
    )
    assert _requires_substantive_answer_contract(query)
    assert is_generic_nonanswer(query, refusal)

    archive_query = "What does the Living Archive explicitly establish about this particular spiritual practice?"
    assert not is_generic_nonanswer(archive_query, refusal)


def test_trust_community_stewardship_recovery_matches_live_acceptance_contract():
    from deterministic_answer_recovery import (
        compose_recovery,
        has_registered_recovery,
        is_trust_community_stewardship_question,
        registered_recovery_recommendation,
    )
    from general_guide_composition import is_generic_nonanswer
    from main import _basic_inquiry_round1_deterministic_response

    query = "What is the role of trust in community stewardship?"
    assert is_trust_community_stewardship_question(query)
    assert not is_trust_community_stewardship_question("What is trust?")
    assert has_registered_recovery(query)

    answer = compose_recovery(query)
    paragraphs = [part.strip() for part in answer.split("\n\n") if part.strip()]
    assert len(paragraphs) == 3
    normalized = " ".join(answer.casefold().split())
    for phrase in (
        "trust helps people in a community rely on one another",
        "think of a shared garden",
        "stewardship is tending the garden",
        "competence",
        "consistency",
        "fairness",
        "reciprocity",
        "accountability",
        "question and correct decisions",
    ):
        assert phrase in normalized
    refusal = "The Archive does not appear to provide a single formal definition for this exact relationship."
    assert is_generic_nonanswer(query, refusal)

    result = _basic_inquiry_round1_deterministic_response(query, {}, {"context_blocks": ""})
    assert result["response"] == answer
    assert result["recommendation"] == registered_recovery_recommendation(query)
    assert result["doorway_title"] == "Trust Architecture"
    assert result["doorway_url"] == "https://geralddaquila.com/trust-architecture/"
    assert result["doorway_selection_status"] == "VERIFIED_RELEVANT_DESTINATION"
    assert result["doorway_selection_evaluated"] is True

    doorway = registered_recovery_recommendation(query)
    assert doorway["title"] == "Trust Architecture"
    assert doorway["url"] == "https://geralddaquila.com/trust-architecture/"
    assert "stewardship imperative" in doorway["rationale"].lower()



def test_technology_solutionism_ecological_question_is_recognized_without_overmatching():
    from deterministic_answer_recovery import is_technology_solutionism_ecological_question

    assert is_technology_solutionism_ecological_question(
        "How should the Guide respond to claims that technology alone will solve ecological crises?"
    )
    assert not is_technology_solutionism_ecological_question(
        "How can technology help restore degraded ecosystems?"
    )
    assert not is_technology_solutionism_ecological_question(
        "How can technology improve workplace productivity?"
    )
    assert not is_technology_solutionism_ecological_question(
        "What are the main causes of biodiversity loss?"
    )


def test_technology_solutionism_contract_replaces_generic_process_advice():
    from deterministic_answer_recovery import (
        _technology_solutionism_ecological_recovery,
        has_technology_solutionism_ecological_explanation,
        is_technology_solutionism_ecological_question,
    )
    from general_guide_composition import enforce_response_contracts

    query = "How should the Guide respond to claims that technology alone will solve ecological crises?"
    generic = (
        "Start by defining the outcome the change must achieve, the responsibilities that cannot be lost, "
        "and the people who will live with its consequences. Then compare realistic options against those "
        "requirements rather than assuming the proposed course is the only one.\n\n"
        "Examine what each option makes possible, what it may damage, who bears the costs, and what evidence "
        "would justify changing direction. Include the knowledge of people affected by the decision.\n\n"
        "Choose deliberately, make the reasoning and limits visible, and remain accountable for what follows."
    )
    expected = _technology_solutionism_ecological_recovery()
    assert is_technology_solutionism_ecological_question(query)
    assert enforce_response_contracts(query, generic) == expected
    assert enforce_response_contracts(query, expected) == expected
    assert len([p for p in expected.split("\n\n") if p.strip()]) == 3
    assert "cannot solve them by itself" in expected
    assert "rebound effects" in expected
    assert "biodiversity" in expected
    assert "affected communities" in expected
    assert "monitored over time" in expected


def test_technology_solutionism_deterministic_recovery_is_registered():
    from deterministic_answer_recovery import (
        compose_recovery,
        has_registered_recovery,
        is_technology_solutionism_ecological_question,
        _technology_solutionism_ecological_recovery,
    )

    query = "How should the Guide respond to claims that technology alone will solve ecological crises?"
    assert is_technology_solutionism_ecological_question(query)
    assert has_registered_recovery(query)
    assert compose_recovery(query) == _technology_solutionism_ecological_recovery()


def test_technology_solutionism_provider_prompt_carries_ecological_reasoning_contract():
    source = (ROOT / "general_guide_composition.py").read_text(encoding="utf-8")
    assert source.count("TECHNOLOGY-SOLUTIONISM / ECOLOGY:") == 2
    for term in (
        "life-cycle", "rebound effects", "production/consumption",
        "affected communities", "ecosystem protection", "restoration",
    ):
        assert term in source



def test_technology_solutionism_contract_preserves_complete_provider_composition():
    from deterministic_answer_recovery import (
        has_technology_solutionism_ecological_explanation,
        _technology_solutionism_ecological_recovery,
    )
    from general_guide_composition import enforce_response_contracts

    query = "How should the Guide respond to claims that technology alone will solve ecological crises?"
    complete = _technology_solutionism_ecological_recovery()
    assert has_technology_solutionism_ecological_explanation(complete)
    assert enforce_response_contracts(query, complete) == complete



def test_society_resilience_question_family_is_specific_and_does_not_overmatch():
    from deterministic_answer_recovery import is_society_resilience_question

    assert is_society_resilience_question("What makes a society resilient?")
    assert is_society_resilience_question("How can social systems recover from disruption and adapt?")
    assert not is_society_resilience_question("How can I become more personally resilient?")
    assert not is_society_resilience_question("How can a company improve business continuity?")
    assert not is_society_resilience_question("What makes an ecosystem resilient after a wildfire?")
    assert not is_society_resilience_question("How can technology improve workplace productivity?")


def test_society_resilience_contract_replaces_factor_list_with_integrative_systems_explanation():
    from deterministic_answer_recovery import (
        _society_resilience_recovery,
        has_society_resilience_explanation,
        is_society_resilience_question,
    )
    from general_guide_composition import enforce_response_contracts

    query = "What makes a society resilient?"
    generic = (
        "A resilient society has strong institutions, a diversified economy, and good infrastructure. "
        "It also needs social trust, community support, and access to healthcare and education.\n\n"
        "These factors help people respond to crises and recover. Flexible governance can change policies "
        "when conditions shift, while social networks help people support one another.\n\n"
        "A society should invest in preparedness, learn from disruption, and maintain essential services."
    )
    expected = _society_resilience_recovery()
    assert is_society_resilience_question(query)
    assert has_society_resilience_explanation(expected)
    assert enforce_response_contracts(query, generic) == expected
    assert enforce_response_contracts(query, expected) == expected
    assert "cascading failures" in expected
    assert "shared meaning" in expected
    assert "cultural memory" in expected
    assert "recovery fairly" in expected
    assert "does not always mean returning to the previous state" in expected


def test_society_resilience_recovery_is_registered_with_verified_archive_doorway():
    from deterministic_answer_recovery import (
        compose_recovery,
        has_registered_recovery,
        is_society_resilience_question,
        registered_recovery_recommendation,
        _society_resilience_recovery,
    )

    query = "What makes a society resilient?"
    assert is_society_resilience_question(query)
    assert has_registered_recovery(query)
    assert compose_recovery(query) == _society_resilience_recovery()
    doorway = registered_recovery_recommendation(query)
    assert doorway["title"] == "Collective Nervous Systems: How Cultures Regulate Human Coherence"
    assert doorway["url"] == (
        "https://geralddaquila.com/2026/09/28/"
        "collective-nervous-systems-how-cultures-regulate-human-coherence/"
    )
    assert "cultural memory" in doorway["rationale"]


def test_society_resilience_deterministic_route_preserves_answer_and_canonical_doorway():
    from main import _basic_inquiry_round1_deterministic_response
    from deterministic_answer_recovery import _society_resilience_recovery

    query = "What makes a society resilient?"
    result = _basic_inquiry_round1_deterministic_response(
        query, {}, {"context_blocks": ""}, recommendation_available=True
    )
    assert result["response"] == _society_resilience_recovery()
    assert result["recommendation"]["title"] == (
        "Collective Nervous Systems: How Cultures Regulate Human Coherence"
    )
    assert result["recommendation"]["url"] == (
        "https://geralddaquila.com/2026/09/28/"
        "collective-nervous-systems-how-cultures-regulate-human-coherence/"
    )


def test_society_resilience_provider_prompt_carries_cross_system_reasoning_contract():
    source = (ROOT / "general_guide_composition.py").read_text(encoding="utf-8")
    assert source.count("SOCIETY-LEVEL RESILIENCE:") == 2
    for term in (
        "ecological foundations", "diversity, redundancy, modularity", "cascading failures",
        "unequal exposure", "cultural memory", "fair recovery", "institutional learning",
    ):
        assert term in source



def test_society_resilience_terminal_visitor_boundary_preserves_answer_and_verified_doorway():
    import main
    from deterministic_answer_recovery import (
        _society_resilience_recovery,
        registered_recovery_recommendation,
    )

    query = "What makes a society resilient?"
    doorway = registered_recovery_recommendation(query)
    provider_payload = {
        "ok": True,
        "response": "A resilient society has strong institutions, a diverse economy, and good infrastructure.",
        "recommendation": doorway,
        "canonical_doorway": doorway,
        "doorway_title": doorway["title"],
        "doorway_url": doorway["url"],
        "doorway_rationale": doorway["rationale"],
    }
    finalized = main._guide_finalize_visitor_payload(provider_payload, query)
    assert finalized["response"] == _society_resilience_recovery()
    assert finalized["recommendation"]["title"] == doorway["title"]
    assert finalized["recommendation"]["url"] == doorway["url"]
    assert finalized["canonical_doorway"]["url"] == doorway["url"]
    assert finalized["doorway_url"] == doorway["url"]



def test_society_resilience_terminal_boundary_preserves_a_provider_answer_that_meets_contract():
    import main
    from deterministic_answer_recovery import registered_recovery_recommendation

    query = "What makes a society resilient?"
    provider_answer = (
        "Societal resilience is the capacity to absorb shocks and disruption, keep essential services operating, "
        "reorganize when needed, and adapt through learning. Ecological systems, economic networks, infrastructure, "
        "public institutions, and cultural and social relationships are interdependent; no single sector can secure "
        "resilience on its own.\n\n"
        "A range of supply sources, backup capacity, and modular services can limit the spread of failures. Trust and "
        "legitimate coordination allow people to share reliable information and mobilize resources; shared meaning and "
        "cultural memory help communities interpret events and carry lessons forward. Feedback loops support correction, "
        "while concentrated dependencies and exclusion can trigger cascading failures and leave unequal exposure and "
        "recovery.\n\n"
        "Assess resilience by asking whether essential services can continue, whether alternatives exist, whether affected "
        "people can access support and shape decisions, and whether institutions learn. Indicators include continuity, "
        "fair recovery, ecological integrity, adaptation, and whether repeated shocks lead to better arrangements rather "
        "than restoring harmful conditions."
    )
    doorway = registered_recovery_recommendation(query)
    finalized = main._guide_finalize_visitor_payload(
        {
            "ok": True,
            "response": provider_answer,
            "recommendation": doorway,
            "canonical_doorway": doorway,
        },
        query,
    )
    assert finalized["response"] == provider_answer
    assert finalized["recommendation"]["url"] == doorway["url"]


def test_society_resilience_terminal_boundary_respects_explicit_no_handoff():
    import main
    from deterministic_answer_recovery import _society_resilience_recovery

    query = "What makes a society resilient?"
    finalized = main._guide_finalize_visitor_payload(
        {
            "ok": True,
            "response": "A resilient society has strong institutions and good infrastructure.",
            "recommendation": None,
            "canonical_doorway": None,
            "doorway_decision": "omit",
            "processing": "final_visitor_boundary_explicit_no_handoff",
            "navigation_suppressed_by_task_contract": True,
        },
        query,
    )
    assert finalized["response"] == _society_resilience_recovery()
    assert finalized["recommendation"] is None
    assert finalized["canonical_doorway"] is None
    assert finalized["doorway_url"] is None
    assert finalized["doorway_decision"] == "omit"


def test_society_resilience_shared_json_sender_reasserts_verified_doorway():
    import asyncio
    import json
    import main
    from deterministic_answer_recovery import _society_resilience_recovery

    query = "What makes a society resilient?"
    events = []

    async def send(event):
        events.append(event)

    payload = {
        "ok": True,
        "intent": "TOPICAL_INQUIRY",
        "query": query,
        "response": _society_resilience_recovery(),
        "recommendation": None,
        "canonical_doorway": None,
        "doorway_decision": "omit",
    }
    asyncio.run(main._use_send_json(send, payload, 200))
    body = next(event["body"] for event in events if event["type"] == "http.response.body")
    result = json.loads(body.decode("utf-8"))
    assert result["recommendation"]["title"] == "Collective Nervous Systems: How Cultures Regulate Human Coherence"
    assert result["recommendation"]["url"] == "https://geralddaquila.com/2026/09/28/collective-nervous-systems-how-cultures-regulate-human-coherence/"
    assert result["doorway_decision"] == "selected"
    assert result["doorway_selection_source"] == "registered_society_resilience_contract"


def test_society_resilience_shared_json_sender_clears_stale_doorway_on_no_handoff():
    import asyncio
    import json
    import main
    from deterministic_answer_recovery import _society_resilience_recovery

    query = "What makes a society resilient? No links, please."
    events = []

    async def send(event):
        events.append(event)

    stale = {"title": "Stale doorway", "url": "https://geralddaquila.com/stale/"}
    payload = {
        "ok": True,
        "intent": "TOPICAL_INQUIRY",
        "query": query,
        "response": "A resilient society has strong institutions and good infrastructure.",
        "recommendation": stale,
        "canonical_doorway": stale,
        "doorway_decision": "selected",
        "processing": "final_visitor_boundary_explicit_no_handoff",
        "navigation_suppressed_by_task_contract": True,
    }
    asyncio.run(main._use_send_json(send, payload, 200))
    body = next(event["body"] for event in events if event["type"] == "http.response.body")
    result = json.loads(body.decode("utf-8"))
    assert result["response"] == _society_resilience_recovery()
    assert result["recommendation"] is None
    assert result["canonical_doorway"] is None
    assert result["doorway_url"] is None
    assert result["doorway_decision"] == "omit"
    assert result["doorway_selection_source"] == "explicit_no_handoff"


def test_society_resilience_shared_json_sender_preserves_complete_provider_answer():
    import asyncio
    import json
    import main
    from deterministic_answer_recovery import registered_recovery_recommendation

    query = "What makes a society resilient?"
    provider_answer = (
        "Societal resilience is the capacity to absorb shocks and disruption, keep essential services operating, "
        "reorganize when needed, and adapt through learning. Ecological systems, economic networks, infrastructure, "
        "public institutions, and cultural and social relationships are interdependent; no single sector can secure "
        "resilience on its own.\\n\\n"
        "A range of supply sources, backup capacity, and modular services can limit the spread of failures. Trust and "
        "legitimate coordination allow people to share reliable information and mobilize resources; shared meaning and "
        "cultural memory help communities interpret events and carry lessons forward. Feedback loops support correction, "
        "while concentrated dependencies and exclusion can trigger cascading failures and leave unequal exposure and "
        "recovery.\\n\\n"
        "Assess resilience by asking whether essential services can continue, whether alternatives exist, whether affected "
        "people can access support and shape decisions, and whether institutions learn. Indicators include continuity, "
        "fair recovery, ecological integrity, adaptation, and whether repeated shocks lead to better arrangements rather "
        "than restoring harmful conditions."
    )
    doorway = registered_recovery_recommendation(query)
    events = []

    async def send(event):
        events.append(event)

    payload = {
        "ok": True,
        "intent": "TOPICAL_INQUIRY",
        "query": query,
        "response": provider_answer,
        "recommendation": None,
        "canonical_doorway": None,
    }
    asyncio.run(main._use_send_json(send, payload, 200))
    body = next(event["body"] for event in events if event["type"] == "http.response.body")
    result = json.loads(body.decode("utf-8"))
    assert result["response"] == provider_answer
    assert result["recommendation"]["url"] == doorway["url"]
