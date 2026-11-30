"""Regression contract for the Guide feedback-loop answer and loading interlude."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTROLLER = ROOT / "wordpress/living-archive-answer-doorway-standard/assets/guide-controller-v489.333.js"
EXEMPLAR = ROOT / "tests/fixtures/feedback_loop_distinction_gold_star.md"


def test_feedback_loop_exemplar_answers_the_requested_distinction():
    answer = EXEMPLAR.read_text(encoding="utf-8").lower()
    for phrase in (
        "reinforcing loop",
        "amplifies an initial change",
        "balancing loop",
        "counteracts a deviation",
        "hypothetical",
        "repeated observations over time",
        "direction and timing",
        "causal direction",
        "archive-grounded example",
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


def test_loading_interlude_cleans_up_in_the_request_finally_path():
    source = CONTROLLER.read_text(encoding="utf-8")
    finally_block = source.split("  } finally {", 1)[1].split("\n  }\n}", 1)[0]
    assert "stopGuideLoadingInterlude(responseText);" in finally_block
    assert "submitBtn.classList.remove('is-loading')" in finally_block


def test_loading_messages_do_not_claim_backend_progress():
    source = CONTROLLER.read_text(encoding="utf-8")
    messages = source.split("var GUIDE_LOADING_INTERLUDE_MESSAGES = [", 1)[1].split("];", 1)[0].lower()
    for forbidden in ("searching archive", "retrieved", "found", "analyzing source"):
        assert forbidden not in messages


def test_wordpress_markup_loads_the_controller_that_owns_the_interlude():
    markup = (ROOT / "wordpress/guide/woody-snippet-76926-universal.html").read_text(encoding="utf-8")
    assert "guide-controller-v489.333.js?ver=489333" in markup
    assert "guide-controller-v489.329.js" not in markup
    assert "Guide waiting interlude: quality-first latency communication" not in markup
