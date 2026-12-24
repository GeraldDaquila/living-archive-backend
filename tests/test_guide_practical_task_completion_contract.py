"""Regression tests for practical task completion at the Guide's terminal boundary."""
from guide_practical_task_completion_contract import (
    classify_practical_task,
    enforce_practical_task_completion,
    response_completes_task,
)
from general_guide_composition import apply_terminal_response_contract
from gold_star_response_floor import evaluate_response_floor


GENERIC = (
    "Start by defining the outcome the change must achieve. Compare realistic options "
    "against the requirements rather than assuming the proposed course is the only one."
)


CASES = (
    (
        "Can you give me a concrete example of how a small nonprofit could implement this accountability protocol without creating excessive bureaucracy?",
        "concrete_example",
    ),
    (
        "What should happen when a leader repeatedly ignores the accountability procedures or refuses to implement corrective action?",
        "enforcement",
    ),
    (
        "How would we know whether these accountability mechanisms are actually working? What should we measure?",
        "measurement",
    ),
    (
        "Can you turn all of this into a simple accountability framework that a 20-person organization could adopt and implement within 30 days?",
        "implementation_plan",
    ),
    (
        "What practical mechanisms can a small nonprofit use to implement an accountability protocol without excessive bureaucracy?",
        "practical_mechanisms",
    ),
)


def test_observed_questions_are_classified_to_the_requested_work_product():
    for question, expected in CASES:
        assert classify_practical_task(question) == expected


def test_deterministic_recoveries_satisfy_their_own_task_contracts():
    for question, task in CASES:
        candidate = enforce_practical_task_completion(question, {"response": GENERIC})
        assert candidate["practical_task_completion"]["task"] == task
        assert candidate["practical_task_completion"]["source_derived"] is False
        assert candidate["practical_task_completion"]["gold_star_certified"] is False
        assert response_completes_task(task, candidate["response"])


def test_terminal_boundary_repairs_generic_candidates_and_preserves_metadata():
    question, expected_task = CASES[1]
    payload = apply_terminal_response_contract(
        question,
        {
            "ok": True,
            "response": "The organization should reflect on its values and communicate clearly.",
            "provider": "test-provider",
            "doorway": {"id": "existing-doorway"},
        },
    )
    assert payload["practical_task_completion"]["task"] == expected_task
    assert "independent" in payload["response"].casefold()
    assert "opportunity to respond" in payload["response"].casefold()
    assert "provider" in payload and payload["provider"] == "test-provider"
    assert payload["doorway"] == {"id": "existing-doorway"}


def test_already_complete_answer_is_not_replaced():
    question, task = CASES[3]
    complete = (
        "Days 1–7: name an owner and agree the protocol. Days 8–14: prepare the register. "
        "Days 15–21: pilot two decisions. Days 22–30: review the results. "
        "Deliverable: a protocol, register, pilot records, and review. The owner reports to the board."
    )
    assert response_completes_task(task, complete)
    payload = enforce_practical_task_completion(question, {"response": complete})
    assert payload["response"] == complete
    assert "practical_task_completion" not in payload


def test_unrelated_questions_are_not_rewritten():
    payload = enforce_practical_task_completion(
        "What is the meaning of stewardship?",
        {"response": GENERIC},
    )
    assert payload["response"] == GENERIC


def test_recovered_answers_are_admissible_as_general_answers_without_source_claims():
    for question, task in CASES:
        candidate = enforce_practical_task_completion(question, {"ok": False, "response": ""})
        floor = evaluate_response_floor(question, candidate, exact_standard=False)
        assert floor["status"] == "pass", (task, floor)
        assert candidate["response_provenance"]["class"] == "deterministic_recovery"
        assert candidate["visitor_transport_recovery"]["status"] == "recovered"
        assert candidate.get("answer_basis") is None
        assert candidate.get("evidence") is None



def test_small_nonprofit_context_does_not_imply_a_timed_plan():
    question = "What practical mechanisms can a small nonprofit use to implement an accountability protocol without excessive bureaucracy?"
    assert classify_practical_task(question) == "practical_mechanisms"
    assert classify_practical_task("Can you turn this into a 30-day accountability framework?") == "implementation_plan"


def test_generic_text_cannot_pass_task_completion_by_keyword_overlap():
    for _, task in CASES:
        assert not response_completes_task(task, GENERIC)


def test_practical_mechanisms_recovery_is_a_concrete_lightweight_toolkit():
    question, task = CASES[-1]
    payload = enforce_practical_task_completion(question, {"response": GENERIC})
    assert payload["practical_task_completion"]["task"] == task
    answer = payload["response"].casefold()
    for required in ("decision record", "conflict", "input", "owner", "reporting", "spot-check"):
        assert required in answer
