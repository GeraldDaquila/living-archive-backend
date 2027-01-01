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
        "unresolved",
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

    # The evidence-insufficiency contract is evaluated at the start of the
    # endpoint. A matching request is converted to a deterministic payload and
    # returned from that branch, so the ordinary provider/retrieval pipeline
    # below it is unreachable for this question. Do not require provider calls
    # to be direct children of this endpoint: routing is delegated by the
    # ordinary path and has changed across refactors.
    early_call = next(
        node for node in ast.walk(endpoint)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "evaluate_response_contract"
    )
    early_gate = next(
        node for node in ast.walk(endpoint)
        if isinstance(node, ast.If)
        and isinstance(node.test, ast.Call)
        and isinstance(node.test.func, ast.Name)
        and node.test.func.id == "is_pre_retrieval_method_recovery"
    )
    assert early_call.lineno < early_gate.lineno

    branch_calls = [
        node for statement in early_gate.body
        for node in ast.walk(statement)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
    ]
    assert any(node.func.id == "apply_response_contract_to_payload" for node in branch_calls)
    assert any(isinstance(node, ast.Return) for statement in early_gate.body for node in ast.walk(statement))
    assert not any(
        node.func.id in {"route_with_model_bank", "fetch_archive_context"}
        for node in branch_calls
    )


def test_non_matching_questions_are_not_captured_by_the_early_boundary():
    question = "How can an organization protect people from institutional self-interest?"
    assert not is_archive_evidence_insufficiency_question(question)
    assert enforce_archive_evidence_insufficiency_response(question, "") is None
