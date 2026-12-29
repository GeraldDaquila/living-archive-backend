from discernment_under_overload_contract import (
    evaluate_discernment_under_overload_response,
    is_discernment_under_overload_question,
)
from gold_star_semantic_contract import classify_question, evaluate_semantic_contract


QUESTION = "How can a person develop discernment under conditions of overload?"


def test_discernment_under_overload_is_a_specific_question_family():
    assert is_discernment_under_overload_question(QUESTION)
    assert classify_question(QUESTION)["type"] == "discernment_under_overload"
    assert not is_discernment_under_overload_question(
        "How should a civic commons compare competing governance options?"
    )


def test_generic_governance_checklist_fails_overload_task_fit():
    screenshot_style_answer = (
        "Start by defining the outcome the change must achieve, the responsibilities "
        "that cannot be lost, and the people who will live with its consequences. "
        "Then compare realistic options against those requirements. Examine what each "
        "option makes possible, what it may damage, who bears the costs, and what evidence "
        "would justify changing direction. Choose deliberately, make the reasoning visible, "
        "and remain accountable for what follows."
    )
    result = evaluate_discernment_under_overload_response(QUESTION, screenshot_style_answer)
    assert result["status"] == "fail"
    assert "explains_overload_effect" in result["hard_failures"]
    assert "directly_addresses_overload" in result["hard_failures"]
    assert evaluate_semantic_contract(
        QUESTION, {"ok": True, "response": screenshot_style_answer}
    )["status"] == "fail"


def test_response_that_explains_overload_and_builds_practice_passes_observable_floor():
    answer = (
        "Overload scatters attention across competing signals, so discernment begins "
        "by restoring enough mental space to notice rather than react. Reduce incoming "
        "noise, pause when urgency is manufactured, and ask which signal is relevant, "
        "supported by evidence, and aligned with the values and people at stake. "
        "Practice this small filter repeatedly: observe, name what is known and assumed, "
        "choose one proportionate next action, then review what changed. Rest and quiet "
        "are not avoidance; they help rebuild attention so judgment can distinguish "
        "importance from intensity."
    )
    result = evaluate_discernment_under_overload_response(QUESTION, answer)
    assert result["status"] == "pass"
    assert evaluate_semantic_contract(QUESTION, {"ok": True, "response": answer})["status"] == "pass"



def test_terminal_recovery_reopens_failed_transport_only_after_contract_pass():
    from general_guide_composition import apply_terminal_response_contract
    from gold_star_response_floor import apply_response_floor_boundary

    failed_payload = {
        "ok": False,
        "query": QUESTION,
        "response": "",
        "error_type": "gold_star_v2_quality_floor_rejected",
        "failure_kind": "application_contract",
        "retryable": False,
    }
    recovered = apply_terminal_response_contract(QUESTION, failed_payload)
    assert recovered["ok"] is True
    assert recovered["response"]
    assert "error_type" not in recovered
    assert recovered["visitor_transport_recovery"]["status"] == "recovered"
    assert recovered["visitor_transport_recovery"]["answer_recovered"] is True
    assert recovered["discernment_under_overload_recovery"]["recovery_validated"] is True
    assert recovered["discernment_under_overload_recovery"]["semantic_certification"] is False

    final_payload, final_status = apply_response_floor_boundary(
        QUESTION, recovered, 503
    )
    assert final_status == 200
    assert final_payload["ok"] is True
    assert final_payload["gold_star_v2_quality_floor"]["status"] == "pass"
    assert final_payload["visitor_transport_recovery"]["http_status_restored"] is True


def test_terminal_deterministic_recovery_preserves_known_upstream_llm_invocation():
    from general_guide_composition import apply_terminal_response_contract

    recovered = apply_terminal_response_contract(
        QUESTION,
        {
            "ok": False,
            "query": QUESTION,
            "response": "",
            "response_provenance": {
                "class": "llm",
                "provider": "test-provider",
                "model": "test-model",
                "llm_invoked": True,
            },
        },
    )
    provenance = recovered["response_provenance"]
    assert provenance["class"] == "deterministic_recovery"
    assert provenance["llm_invoked"] is True
    assert provenance["upstream_class"] == "llm"
    assert provenance["upstream_provider"] == "test-provider"
    assert provenance["upstream_model"] == "test-model"
    assert provenance["llm_candidate_admitted"] is False


def test_terminal_deterministic_recovery_does_not_invent_no_llm_invocation():
    from general_guide_composition import apply_terminal_response_contract

    recovered = apply_terminal_response_contract(
        QUESTION,
        {"ok": False, "query": QUESTION, "response": ""},
    )
    provenance = recovered["response_provenance"]
    assert "llm_invoked" not in provenance
    assert provenance["llm_invocation_status"] == "not_recorded_upstream"
    assert provenance["llm_candidate_admitted"] is False



def test_outer_visitor_runs_terminal_recovery_before_shared_floor_and_rechecks_after():
    import ast
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    boundary = next(
        node for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name == "_guide_outer_visitor_response_boundary"
    )
    calls = [
        (node.lineno, ast.unparse(node.func))
        for node in ast.walk(boundary)
        if isinstance(node, ast.Call)
    ]
    terminal_contract_lines = sorted(
        line for line, func in calls
        if func.endswith("general_guide_composition.apply_terminal_response_contract")
    )
    floor_line = next(
        line for line, func in calls
        if func.endswith("apply_response_floor_boundary")
    )
    assert len(terminal_contract_lines) >= 2
    assert terminal_contract_lines[0] < floor_line < terminal_contract_lines[-1]


def test_quality_contract_rejects_checklist_without_discernment_definition_or_growth_arc():
    answer = "When overloaded, prioritize tasks, pause, filter noise, take rest, and review your habits. Practice attention and focus on what matters."
    result = evaluate_discernment_under_overload_response(QUESTION, answer)
    assert result["status"] == "fail"
    assert "distinguishes_discernment_from_efficiency" in result["hard_failures"]
    assert "includes_values_consequences_or_missing_perspective" in result["hard_failures"]
    assert "includes_uncertainty_and_proportionate_action" in result["hard_failures"]


def test_recovery_answer_has_definition_mechanism_filter_values_growth_and_humility():
    from general_guide_composition import apply_terminal_response_contract
    result = apply_terminal_response_contract(QUESTION, {"ok": True, "response": "generic checklist"})
    answer = result["response"]
    assert evaluate_discernment_under_overload_response(QUESTION, answer)["status"] == "pass"
    assert "Discernment is not merely" in answer
    assert "review what you saw correctly" in answer
    assert "humble about what is unknown" in answer
