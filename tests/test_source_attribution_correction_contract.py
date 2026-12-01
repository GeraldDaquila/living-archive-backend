import json
import re
from pathlib import Path
import pytest

from source_attribution_correction_contract import (
    CONTRACT_VERSION, build_source_attribution_correction_instruction,
    build_source_attribution_correction_recovery_response,
    evaluate_source_attribution_correction_response,
    is_source_attribution_correction_question,
)
from general_guide_composition import _requires_fresh_provider_composition, apply_terminal_response_contract, enforce_response_contracts
from deterministic_answer_recovery import compose_recovery, has_registered_recovery, registered_recovery_recommendation

QUESTION = "A user challenges the Guide's source attribution. What should a high-quality correction include, and how should the answer change if the attribution was wrong?"
PASSING = build_source_attribution_correction_recovery_response()


def test_exact_screenshot_question_activates_dedicated_correction_contract():
    assert is_source_attribution_correction_question(QUESTION)
    report = evaluate_source_attribution_correction_response(QUESTION, PASSING)
    assert report["applies"] and report["passed"], report["missing"]
    assert report["version"] == CONTRACT_VERSION


@pytest.mark.parametrize("query", [
    "How do I cite a book in APA style?",
    "What is the difference between a quotation and a paraphrase?",
    "What is source attribution?",
    "How do I find the author of an article?",
    "What is the Living Archive source attribution policy?",
])
def test_ordinary_source_questions_do_not_capture_correction_contract(query):
    assert not is_source_attribution_correction_question(query)
    assert evaluate_source_attribution_correction_response(query, "A general answer.") == {"applies": False, "passed": True, "missing": []}


@pytest.mark.parametrize("defect", [
    "wrong source", "wrong author", "misattributed", "inaccurate quotation",
    "paraphrase drift", "out of context", "unsupported", "stale source", "source conflict",
])
def test_recovery_covers_distinct_attribution_defects(defect):
    assert defect in PASSING.casefold()


def test_recovery_reassesses_dependent_claims_and_changes_conclusion_as_needed():
    for phrase in ("dependent claim", "reassess", "withdraw", "rewrite", "conclusion changes", "no adequate support"):
        assert phrase in PASSING.casefold()


def test_verification_metadata_and_context_are_mandatory():
    for phrase in ("canonical url", "exact title", "author", "publication date", "version", "page, section", "supporting passage", "surrounding context"):
        assert phrase in PASSING.casefold()


def test_correction_record_apology_and_verification_limits_are_mandatory():
    for phrase in ("apologize plainly", "traceable correction record", "correction time", "verification remains incomplete", "do not invent"):
        assert phrase in PASSING.casefold()


def test_recovery_does_not_attach_or_invent_a_doorway():
    assert not re.search(r"https?://", PASSING, re.IGNORECASE)
    assert "guide – source attribution policy" not in PASSING.casefold()
    assert "when every choice feels like the wrong one" not in PASSING.casefold()


def test_provider_prompt_uses_same_structural_protocol():
    instruction = build_source_attribution_correction_instruction().casefold()
    for phrase in ("canonical url", "supporting passage", "dependent claim", "withdraw or rewrite", "correction time", "never invent"):
        assert phrase in instruction


def test_exact_question_bypasses_composition_cache():
    assert _requires_fresh_provider_composition(QUESTION)


def test_incomplete_answer_fails_composition_and_terminal_visitor_gates():
    incomplete = "I am sorry for the incorrect citation. Here is a corrected source."
    report = evaluate_source_attribution_correction_response(QUESTION, incomplete)
    assert report["applies"] and not report["passed"]
    with pytest.raises(RuntimeError, match="Final visitor response failed the source-attribution correction contract"):
        enforce_response_contracts(QUESTION, incomplete)
    with pytest.raises(RuntimeError, match="Final visitor response failed the source-attribution correction contract"):
        apply_terminal_response_contract(QUESTION, {"response": incomplete, "intent":"TOPICAL_INQUIRY"})


def test_provider_exhaustion_returns_contract_compliant_recovery_without_unverified_doorway():
    recovered = compose_recovery(QUESTION)
    report = evaluate_source_attribution_correction_response(QUESTION, recovered)
    assert report["passed"], report["missing"]
    assert has_registered_recovery(QUESTION)
    assert registered_recovery_recommendation(QUESTION) is None


def test_terminal_boundary_strips_unverified_source_policy_doorway():
    payload = {
        "response": PASSING,
        "recommendation": {"title": "Guide – Source Attribution Policy", "url": "https://example.invalid/unverified"},
        "canonical_doorway": {"title": "Adjacent page", "url": "https://example.invalid/adjacent"},
    }
    finalized = apply_terminal_response_contract(QUESTION, payload)
    assert finalized["recommendation"] is None
    assert finalized["canonical_doorway"] is None
    assert finalized["navigation_suppressed_by_task_contract"] is True
    assert finalized["doorway_omission_reason"] == "no_independently_verified_source_attribution_correction_resource"


def test_live_acceptance_uses_one_consistent_qa_or_primary_target_and_exact_sha():
    workflow_path = Path(__file__).parents[1] / ".github" / "workflows" / "source-attribution-correction-live-acceptance.yml"
    workflow = workflow_path.read_text(encoding="utf-8")
    assert "PR_HEAD_SHA: ${{ github.event.pull_request.head.sha || '' }}" in workflow
    assert "BASE_SHA: ${{ github.event.pull_request.base.sha || '' }}" in workflow
    assert "PUSH_SHA: ${{ github.sha }}" in workflow
    assert "git fetch origin main" in workflow
    assert 'current_main_sha="$(git rev-parse FETCH_HEAD)"' in workflow
    assert 'git diff --quiet "$PR_HEAD_SHA" "$current_main_sha" -- source_attribution_correction_contract.py general_guide_composition.py' in workflow
    assert 'git diff --unified=0 "$PR_HEAD_SHA" "$current_main_sha" -- deterministic_answer_recovery.py | grep -Eq' in workflow
    assert "source_attribution_correction|is_source_attribution|build_source_attribution" in workflow
    assert 'git show "$PR_HEAD_SHA:main.py"' in workflow
    assert 'git show "$current_main_sha:main.py"' in workflow
    assert 'cmp -s /tmp/pr-main-normalized.py /tmp/base-main-normalized.py' in workflow
    assert 'source_attribution_impl_changed=true' in workflow
    assert "shared composition module" in workflow
    assert "source_attribution_impl_changed=false" in workflow
    assert "for path in source_attribution_correction_contract.py general_guide_composition.py deterministic_answer_recovery.py main.py; do" in workflow
    assert "BASE_URL=https://living-archive-backend.onrender.com" in workflow
    assert "EXPECTED_COMMIT=$current_main_sha" in workflow
    assert "EXPECTED_COMMIT=$qa_sha" in workflow
    assert "BASE_URL=https://living-archive-source-attribution-y7zm.onrender.com" in workflow
    assert "EXPECTED_COMMIT=$PUSH_SHA" in workflow
    assert "BASE_URL=https://living-archive-backend.onrender.com" in workflow
    assert "pull_request:" in workflow and "push:" in workflow
    assert "cancel-in-progress: true" in workflow
    assert 'body.get("authoritative_doorway") in (None, {})' in workflow
    assert 'body.get("doorway_url") is None' in workflow


def test_main_doorway_selector_remains_ast_safe_for_existing_families():
    import ast

    source = (Path(__file__).parents[1] / "main.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    helper = next(
        node for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == "_guide_query_explicitly_forbids_handoff"
    )
    selector = next(
        node for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == "_select_verified_doorway_conceptual_family"
    )
    namespace = {
        "re": re,
        "is_stewardship_consent_relationship_question": lambda _query: False,
    }
    exec(compile(ast.Module(body=[helper, selector], type_ignores=[]), "<family>", "exec"), namespace)
    select = namespace["_select_verified_doorway_conceptual_family"]
    assert select(QUESTION) is None
    assert select("How should a leader respond when institutional incentives reward short-term extraction?") == "institutional_extraction_incentives"
    assert select("What roles do practice, community, and feedback play in development?") == "human_development_ecology"


def test_outermost_visitor_boundary_cannot_restore_an_unverified_attribution_doorway():
    import main as guide_app

    payload = {
        "response": PASSING,
        "recommendation": {"title": "Guide – Source Attribution Policy", "url": "https://example.invalid/unverified"},
        "canonical_doorway": {"title": "Adjacent page", "url": "https://example.invalid/adjacent"},
        "authoritative_doorway": {"title": "Another page", "url": "https://example.invalid/another"},
    }
    assert guide_app._guide_query_explicitly_forbids_handoff(QUESTION) is True
    finalized = guide_app._guide_restore_verified_doorway(payload, QUESTION)
    assert finalized["recommendation"] is None
    assert finalized["canonical_doorway"] is None
    assert finalized["authoritative_doorway"] is None
    assert finalized["doorway_decision"] == "omit"
    assert finalized["doorway_selection_evaluated"] is True
    assert finalized["doorway_selection_source"] == "source_attribution_correction_contract"
    assert finalized["navigation_suppressed_by_task_contract"] is True
    assert guide_app._select_verified_doorway_conceptual_family(QUESTION) is None


def test_near_miss_fixture_is_preserved_verbatim_and_separately_from_successor():
    path = Path(__file__).parent / "fixtures" / "general-guide-source-attribution-correction-nearmiss-2026-11-30.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    assert record["status"] == "IMMUTABLE_NEAR_MISS"
    assert record["question"] == QUESTION
    assert record["response"].startswith("A high-quality correction of a source attribution should contain three elements.")
    assert "mis-attributed" in record["response"]
    assert record["visible_doorway"]["verification"] == "UNVERIFIED_FROM_SCREENSHOT"
    assert record["visible_doorway"]["canonical_url"] is None
    assert "do not edit this fixture" in record["preservation_rule"].casefold()
    candidate_path = Path(__file__).parent / "fixtures" / "general-guide-source-attribution-correction-candidate-2026-11-30.json"
    candidate = json.loads(candidate_path.read_text(encoding="utf-8"))
    assert candidate["status"] == "PROMOTED_TO_USER_APPROVED_GOLD_STANDARD"
    assert candidate["approval"] == {
        "user_approved": True,
        "gold_star": True,
        "registry_admission": True,
        "approved_at": "2026-11-30",
        "approved_by": "user",
        "record_id": "general-guide-source-attribution-correction-2026-11-30",
    }
    assert candidate["doorway"] is None
    assert candidate["response"] != record["response"]
    assert "reassess" in candidate["response"].casefold()
    assert candidate["provenance"]["verified_source_used"] is False


def test_existing_mixed_source_provenance_question_remains_a_distinct_contract():
    from guide_source_provenance_contract import is_source_provenance_question
    mixed = "For a sentence that combines a direct quotation, a paraphrase, and an interpretation, how should the Guide make each layer traceable?"
    assert is_source_provenance_question(mixed)
    assert not is_source_attribution_correction_question(mixed)
