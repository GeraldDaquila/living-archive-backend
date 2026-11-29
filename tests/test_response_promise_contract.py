"""Regression tests for explicit promise-to-delivery completeness."""
import json
from pathlib import Path
from response_promise_contract import (
    evaluate_response_promise_completeness,
    build_incomplete_promise_recovery,
    build_response_promise_instruction,
)


FIXTURE_PATH = (
    Path(__file__).parent
    / "fixtures"
    / "general-guide-urgency-fear-ambition-soul-direction-nearmiss-2026-11-29.json"
)
NEAR_MISS_FIXTURE = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
NEAR_MISS = NEAR_MISS_FIXTURE["response"]


def test_exact_visitor_near_miss_fails_because_promised_distinctions_are_absent():
    assert NEAR_MISS_FIXTURE["disposition"] == "IMMUTABLE_NEAR_MISS"
    assert NEAR_MISS_FIXTURE["related_issue"] == 2301
    report = evaluate_response_promise_completeness(NEAR_MISS)
    assert report["applies"] is True
    assert report["passed"] is False
    assert any(item["kind"] == "distinctions" for item in report["missing"])


def test_complete_explanation_after_promise_passes():
    answer = (
        "What follows is a way to compare the two approaches. The first approach protects "
        "short-term stability by limiting immediate change, whereas the second changes the "
        "source of the problem and requires more preparation and a clear way to limit unintended costs."
    )
    report = evaluate_response_promise_completeness(answer)
    assert report["applies"] is True
    assert report["passed"] is True


def test_following_steps_must_be_explained_not_merely_announced():
    incomplete = "The following three steps will help: first, pause; second, reflect."
    report = evaluate_response_promise_completeness(incomplete)
    assert report["applies"] is True
    assert report["passed"] is False


def test_direct_concise_answer_without_forward_promise_is_not_penalized():
    answer = "Urgency presses for immediate action; considered direction can withstand reflection."
    report = evaluate_response_promise_completeness(answer)
    assert report["applies"] is False
    assert report["passed"] is True


def test_recovery_is_transparent_and_does_not_repeat_the_unfulfilled_promise():
    recovery = build_incomplete_promise_recovery()
    report = evaluate_response_promise_completeness(recovery)
    assert report["passed"] is True
    assert "incomplete" in recovery.lower()
    assert "finished answer" in recovery.lower()


def test_instruction_requires_substantive_delivery_and_preserves_source_boundaries():
    instruction = build_response_promise_instruction().lower()
    assert "substantive explanation" in instruction
    assert "source boundaries" in instruction
    assert "resource links" in instruction



def test_shared_guide_contract_replaces_incomplete_promise_with_transparent_recovery():
    import general_guide_composition as guide

    answer = guide.enforce_response_contracts(
        "Where am I confusing urgency, fear, ambition, or spiritual excitement with genuine soul direction?",
        NEAR_MISS,
    )
    assert "Urgency presses for immediate action" in answer
    assert "Fear organizes attention around a perceived threat" in answer
    assert "Ambition is drawn toward an outcome" in answer
    assert "Spiritual excitement can bring genuine inspiration" in answer
    assert "bounded experiment" in answer
    assert "not Archive doctrine" in answer


def test_terminal_boundary_checks_completeness_even_when_doorway_is_suppressed():
    import general_guide_composition as guide

    payload = guide.apply_terminal_response_contract(
        "A visitor asks a reflective question.",
        {
            "response": "The following three distinctions are useful. The Archive does not offer a formal diagnostic checklist.",
            "navigation_suppressed_by_task_contract": True,
            "doorway_decision": "omit",
        },
    )
    assert payload["response_completeness_gate"]["status"] == "failed_closed"
    assert "That response was incomplete" in payload["response"]


def test_safety_interrupt_is_not_rewritten_by_promise_completeness_gate():
    import general_guide_composition as guide

    payload = {
        "intent": "SAFETY_INTERRUPT",
        "response": "What follows is a detailed explanation.",
    }
    assert guide.apply_terminal_response_contract("safety", payload) is payload


def test_explicit_three_item_commitment_requires_all_three_substantive_items():
    incomplete = (
        "The following three distinctions matter. "
        "- Urgency presses for immediate action because delay feels intolerable.\n"
        "- Fear narrows attention toward threat and avoidance."
    )
    report = evaluate_response_promise_completeness(incomplete)
    assert report["passed"] is False
    assert any(item["required_units"] == 3 for item in report["missing"])


def test_explicit_three_item_commitment_passes_when_all_three_are_explained():
    complete = (
        "The following three distinctions matter.\n"
        "- Urgency presses for immediate action because delay feels intolerable.\n"
        "- Fear narrows attention toward threat and avoidance.\n"
        "- Ambition organizes effort around achievement, recognition, or status."
    )
    report = evaluate_response_promise_completeness(complete)
    assert report["passed"] is True


def test_exact_near_miss_is_repaired_at_terminal_boundary_even_without_doorway():
    import general_guide_composition as guide

    payload = guide.apply_terminal_response_contract(
        NEAR_MISS_FIXTURE["question"],
        {
            "response": NEAR_MISS,
            "navigation_suppressed_by_task_contract": True,
            "doorway_decision": "omit",
        },
    )
    assert payload["soul_direction_discernment_gate"]["status"] == "deterministic_recovery_applied"
    assert payload["soul_direction_discernment_gate"]["recovery_validated"] is True
    for term in ("Urgency", "Fear", "Ambition", "Spiritual excitement", "bounded experiment", "not Archive doctrine"):
        assert term.lower() in payload["response"].lower()


def test_comparison_promise_fails_when_only_the_compared_items_are_named():
    answer = (
        "I will compare A and B. The first option prioritizes speed and flexibility. "
        "The second option prioritizes predictability and control."
    )
    report = evaluate_response_promise_completeness(answer)
    assert report["passed"] is False
    assert any(
        item["kind"] == "comparison"
        and item["missing_component"] == "comparison_relation"
        for item in report["missing"]
    )


def test_concise_comparison_passes_when_the_relationship_is_explicit():
    answer = "I will compare A and B: A is faster than B, while B is more reliable than A."
    report = evaluate_response_promise_completeness(answer)
    assert report["applies"] is True
    assert report["passed"] is True


def test_way_to_compare_promise_fails_when_it_only_names_the_options():
    answer = (
        "What follows is a way to compare A and B. A prioritizes speed and flexibility. "
        "B prioritizes predictability and control."
    )
    report = evaluate_response_promise_completeness(answer)
    assert report["passed"] is False
    assert any(
        item["kind"] == "comparison"
        and item["missing_component"] == "comparison_relation"
        for item in report["missing"]
    )



def test_sacred_infrastructure_nearmiss_fixture_is_preserved_and_recovered():
    import json
    from pathlib import Path
    import general_guide_composition as guide
    from response_promise_contract import evaluate_response_promise_completeness
    from sacred_infrastructure_contract import evaluate_sacred_infrastructure_response

    fixture_path = (
        Path(__file__).parent / "fixtures"
        / "general-guide-sacred-infrastructure-four-forms-nearmiss-2026-11-29.json"
    )
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    assert fixture["status"] == "IMMUTABLE_NEAR_MISS"
    query = fixture["question"]
    near_miss = fixture["response"]
    assert evaluate_response_promise_completeness(near_miss)["passed"] is False
    recovered = guide.enforce_response_contracts(query, near_miss)
    report = evaluate_sacred_infrastructure_response(query, recovered)
    assert report["applies"] is True and report["passed"] is True
    for term in ("Relationships", "Places", "Practices", "Institutions"):
        assert term in recovered
    for term in ("listen", "consent", "maintain", "Care is sustained participation"):
        assert term.lower() in recovered.lower()

    payload = guide.apply_terminal_response_contract(query, {"response": near_miss})
    assert payload["sacred_infrastructure_gate"]["status"] == "deterministic_recovery_applied"
    assert payload["sacred_infrastructure_gate"]["recovery_validated"] is True
    assert payload["response"] == recovered


def test_truncated_four_main_categories_promise_fails_closed():
    answer = (
        "To identify what already exists around you, look for the conditions held in common. "
        "These typically fall into four main"
    )
    report = evaluate_response_promise_completeness(answer)
    assert report["applies"] is True
    assert report["passed"] is False
