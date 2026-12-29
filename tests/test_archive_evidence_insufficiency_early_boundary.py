"""Regression coverage for the evidence-insufficiency early visitor boundary."""

import ast
from pathlib import Path

from archive_evidence_insufficiency_contract import (
    enforce_archive_evidence_insufficiency_response,
    is_archive_evidence_insufficiency_question,
)


QUESTION = (
    "When the Living Archive does not contain enough evidence to answer a "
    "visitor's question confidently, what should USE do—and what should it avoid doing?"
)


def test_calibration_question_is_recognized_and_has_a_complete_bounded_recovery():
    assert is_archive_evidence_insufficiency_question(QUESTION)
    recovery = enforce_archive_evidence_insufficiency_response(QUESTION, "")
    assert isinstance(recovery, dict)
    answer = recovery["response"]
    assert len(answer) >= 650
    for required in (
        "directly establishes",
        "inferred",
        "unknown",
        "retrieved",
        "specific missing passage",
        "cannot be accessed",
        "inventing sources",
        "canonical",
        "uncertainty",
    ):
        assert required.casefold() in answer.casefold()


def test_evidence_insufficiency_is_resolved_before_provider_or_retrieval_routing():
    source = (
        Path(__file__).resolve().parents[1] / "main.py"
    ).read_text(encoding="utf-8")
    module = ast.parse(source)
    endpoint = next(
        node for node in module.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name == "_basic_inquiry_response"
    )
    calls = [
        node for node in ast.walk(endpoint)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
    ]
    early_call = next(
        node for node in calls
        if node.func.id == "enforce_archive_evidence_insufficiency_response"
    )
    early_guard = next(
        node for node in endpoint.body
        if isinstance(node, ast.If)
        and "_evidence_insufficiency_recovery" in ast.unparse(node.test)
    )
    # This route now resolves and returns at the request boundary; provider and
    # retrieval routing live behind downstream helpers, not in this function.
    assert early_call.lineno < early_guard.lineno
    assert any(isinstance(node, ast.Return) for node in ast.walk(early_guard))
    assert "provider_invoked=false" in source
    assert "retrieval_invoked=false" in source
    assert "archive_evidence_insufficiency_early_boundary" in source


def test_non_matching_questions_are_not_captured_by_the_early_boundary():
    question = "How can an organization protect people from institutional self-interest?"
    assert not is_archive_evidence_insufficiency_question(question)
    assert enforce_archive_evidence_insufficiency_response(question, "") is None
