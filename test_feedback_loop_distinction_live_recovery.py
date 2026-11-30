"""Production-path contract for the Archive-grounded feedback-loop answer."""

from pathlib import Path

from general_guide_composition import compose, feedback_loop_distinction_recovery
from gold_star_semantic_contract import evaluate_semantic_contract

QUESTION = (
    "How can the Guide distinguish a reinforcing feedback loop from a balancing one "
    "in a short Archive example, and what evidence would support the distinction?"
)
SOURCE_URL = "https://geralddaquila.com/2026/04/07/how-systems-shape-behavior/"


def test_feedback_loop_recovery_uses_the_verified_archive_examples_and_limits():
    result = feedback_loop_distinction_recovery(QUESTION)
    assert result is not None
    answer = result["response"]
    for required in (
        "reinforcing loop amplifies an initial change",
        "success → more opportunity → more success",
        "power → more influence → more power",
        "balancing loop counteracts the initial deviation",
        "rising cost → reduced demand → stabilization",
        "stress → withdrawal → temporary relief",
        "repeated observations over time",
        "direction and timing",
        "Correlation does not establish causal direction",
        "direct Archive evidence",
    ):
        assert required.casefold() in answer.casefold()
    assert result["answer_basis"]["kind"] == "verified_archive_source"
    assert result["evidence"][0]["url"] == SOURCE_URL
    assert result["recommendation"]["url"] == SOURCE_URL
    evaluation = evaluate_semantic_contract(QUESTION, {"ok": True, "response": answer})
    assert evaluation["question_type"] == "feedback_loop_distinction"
    assert evaluation["hard_failures"] == []


def test_feedback_loop_recovery_short_circuits_provider_composition():
    result = compose(use_core=None, query=QUESTION, context_data={})
    assert result is not None
    assert result["provider"] == "verified_archive_feedback_loop_recovery"
    assert result["recommendation"]["url"] == SOURCE_URL
    assert "success → more opportunity → more success" in result["response"]


def test_feedback_loop_recovery_does_not_capture_unrelated_questions():
    assert feedback_loop_distinction_recovery(
        "How do reinforcing incentives affect team performance?"
    ) is None


def test_provider_exhaustion_and_terminal_doorway_preserve_the_specialized_contract():
    source = Path(__file__).resolve().parent.joinpath("main.py").read_text(encoding="utf-8")
    provider_start = source.index("def _basic_inquiry_provider_exhaustion_response")
    provider_end = source.index("\ndef _basic_inquiry_round1_deterministic_response", provider_start)
    provider_block = source[provider_start:provider_end]
    assert "_guide_composition.feedback_loop_distinction_recovery(query)" in provider_block
    doorway_start = source.index("def _guide_restore_verified_doorway")
    doorway_end = source.index("\ndef ", doorway_start + 5)
    doorway_block = source[doorway_start:doorway_end]
    assert 'safe.get("provider") == "verified_archive_feedback_loop_recovery"' in doorway_block
    assert SOURCE_URL in doorway_block
