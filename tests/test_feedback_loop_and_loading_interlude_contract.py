"""Regression contract for the Guide feedback-loop answer and loading interlude."""

from pathlib import Path

from gold_star_semantic_contract import classify_question, evaluate_semantic_contract
from gold_star_question_contract import build_question_contract, validate_question_contract

ROOT = Path(__file__).resolve().parents[1]
CONTROLLER = ROOT / "wordpress/living-archive-answer-doorway-standard/assets/guide-controller-v489.334.js"
EXEMPLAR = ROOT / "tests/fixtures/feedback_loop_distinction_gold_star.md"


def test_feedback_loop_exemplar_answers_the_requested_distinction_with_archive_provenance():
    answer = EXEMPLAR.read_text(encoding="utf-8").lower()
    for phrase in (
        "reinforcing loop",
        "amplifies the initial movement",
        "success → more opportunity → more success",
        "power → more influence → more power",
        "balancing loop",
        "rising cost → reduced demand → stabilization",
        "stress → withdrawal → temporary relief",
        "repeated observations over time",
        "direction and timing",
        "causal direction",
        "does not establish",
        "direct archive evidence",
        "conceptual sequences, not reported longitudinal studies",
    ):
        assert phrase in answer


def test_loading_interlude_is_owned_by_the_request_controller():
    source = CONTROLLER.read_text(encoding="utf-8")
    assert "function startGuideLoadingInterlude(responseText)" in source
    assert "function stopGuideLoadingInterlude(responseText)" in source
    assert "GUIDE_LOADING_INTERLUDE_MESSAGES" in source
    assert "window.setInterval(function ()" in source
    assert "window.clearInterval(guideLoadingInterludeTimer)" in source
    assert "prefers-reduced-motion: reduce" in source
    assert "startGuideLoadingInterlude(responseText);" in source
    assert "stopGuideLoadingInterlude(responseText);" in source
    assert "interlude.hidden = false;" in source
    assert "interlude.hidden = true;" in source
    assert "Some questions are clearer when they are not hurried." in source
    assert "A useful answer sometimes begins by resisting the first conclusion." in source
    assert "}, 2800);" in source
    assert "document.createElement('div')" in source
    assert "responseText.parentNode.insertBefore(interlude, responseText.nextSibling);" in source
    assert "never degrade silently to a static one-line fallback" in source
    assert "}, 540);" in source
    assert "fade-out before swapping the copy" in source
    assert "window.requestAnimationFrame(function ()" in source


def test_loading_interlude_cleans_up_in_the_request_finally_path():
    source = CONTROLLER.read_text(encoding="utf-8")
    request_body = source.split("async function useGuideSubmit", 1)[1]
    finally_block = request_body.split("  } finally {", 1)[1].split("\n  }\n}", 1)[0]
    assert "stopGuideLoadingInterlude(responseText);" in finally_block
    assert "submitBtn.classList.remove('is-loading')" in finally_block


def test_loading_messages_do_not_claim_backend_progress():
    source = CONTROLLER.read_text(encoding="utf-8")
    messages = source.split("var GUIDE_LOADING_INTERLUDE_MESSAGES = [", 1)[1].split("];", 1)[0].lower()
    for forbidden in ("searching archive", "retrieved", "found", "analyzing source"):
        assert forbidden not in messages


def test_wordpress_markup_loads_the_controller_that_owns_the_interlude():
    markup = (ROOT / "wordpress/guide/woody-snippet-76926-universal.html").read_text(encoding="utf-8")
    assert CONTROLLER.exists()
    assert CONTROLLER.name == "guide-controller-v489.334.js"
    assert "guide-controller-v489.329.js" not in markup
    assert "Guide waiting interlude: quality-first latency communication" not in markup


def test_feedback_loop_question_routes_to_a_specific_quality_contract():
    query = ("How can the Guide distinguish a reinforcing feedback loop from a balancing one "
             "in a short Archive example, and what evidence would support the distinction?")
    assert classify_question(query)["type"] == "feedback_loop_distinction"


def test_feedback_loop_contract_rejects_the_original_epistemic_layer_substitution():
    query = ("How can the Guide distinguish a reinforcing feedback loop from a balancing one "
             "in a short Archive example, and what evidence would support the distinction?")
    near_miss = ("The Guide separates direct Archive claims, Guide synthesis, and orientation. "
                 "These layers help keep interpretation clear.")
    result = evaluate_semantic_contract(query, {"ok": True, "response": near_miss})
    assert result["question_type"] == "feedback_loop_distinction"
    assert set(result["hard_failures"]) >= {
        "reinforcing_loop_defined_as_amplifying", "balancing_loop_defined_as_counteracting",
        "causal_cycle_traced", "temporal_evidence_named",
        "causation_distinguished_from_correlation", "archive_provenance_bounded",
    }


def test_feedback_loop_exemplar_satisfies_the_specific_quality_contract():
    query = ("How can the Guide distinguish a reinforcing feedback loop from a balancing one "
             "in a short Archive example, and what evidence would support the distinction?")
    answer = EXEMPLAR.read_text(encoding="utf-8")
    result = evaluate_semantic_contract(query, {"ok": True, "response": answer})
    assert result["question_type"] == "feedback_loop_distinction"
    assert result["hard_failures"] == []


def test_feedback_loop_contract_is_not_bound_to_one_archive_example():
    query = ("How can the Guide distinguish a reinforcing feedback loop from a balancing one "
             "in a short Archive example, and what evidence would support the distinction?")
    answer = (
        "A reinforcing loop amplifies an initial increase: adoption increases visibility, "
        "visibility attracts users, and more users further increase adoption; the causal cycle feeds back. "
        "A balancing loop counteracts a deviation: pressure triggers corrective action that reduces the deviation "
        "and returns the system toward its target; as the deviation falls, corrective pressure eases. "
        "Evidence includes repeated observations over time and the direction and timing of changes. "
        "Correlation does not establish causal direction. The Archive source passage is direct Archive evidence "
        "for the conceptual example, but it does not establish empirical causation."
    )
    result = evaluate_semantic_contract(query, {"ok": True, "response": answer})
    assert result["hard_failures"] == []


def test_feedback_loop_question_builds_a_specific_prompt_contract():
    query = ("How can the Guide distinguish a reinforcing feedback loop from a balancing one "
             "in a short Archive example, and what evidence would support the distinction?")
    contract = build_question_contract(query)
    assert contract["task"]["primary"] == "feedback_loop_distinction_candidate"
    assert contract["domain"]["primary"] == "systems_thinking"
    assert contract["requested_outcome"] == (
        "distinguish_reinforcing_and_balancing_feedback_loops_with_causal_examples_and_evidence"
    )
    assert contract["reasoning_mode"] == "causal_feedback_loop_distinction"
    assert contract["response"]["shape"] == "reinforcing_vs_balancing_feedback_loop_explanation"
    assert validate_question_contract(contract)["valid"] is True


def test_loading_interlude_has_quiet_secondary_typography_and_fade_only_motion():
    markup = (ROOT / "wordpress/guide/woody-snippet-76926-universal.html").read_text(encoding="utf-8")
    interlude_css = markup.split(".archive-waiting-interlude {", 1)[1].split("}", 1)[0]
    assert "font-size: 15px" in interlude_css
    assert "font-style: italic" in interlude_css
    assert "font-weight: 400" in interlude_css
    assert "transition: opacity 540ms ease-in-out" in interlude_css
    assert "transform: none" in interlude_css
    assert CONTROLLER.exists()
    assert "v489.334-quiet-loading-interlude" in CONTROLLER.read_text(encoding="utf-8")
