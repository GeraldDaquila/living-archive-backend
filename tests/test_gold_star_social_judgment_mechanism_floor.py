"""Regression tests for the exact social-judgment mechanism answer floor."""
from gold_star_response_floor import evaluate_response_floor, apply_response_floor_boundary

QUESTION = "How do fear, identity, belonging, and status influence judgment?"

GENERIC_ANSWER = (
    "A useful starting point is to ask how fear, identity, belonging, and status influence judgment "
    "through particular conditions rather than assuming a single direct cause. Repeated signals, "
    "incentives, relationships, constraints, and consequences can make some choices feel normal, "
    "rewarded, risky, or difficult even when formal rules say something different. "
    "The next question is what mechanisms are actually operating: what people observe others doing, "
    "what behavior is rewarded or tolerated, whose judgment carries authority, and what happens "
    "when concerns are raised. Patterns become more consequential when these conditions reinforce "
    "one another over time and make correction harder or easier. This is a starting explanation "
    "rather than a claim about a specific case. A stronger account identifies the relationships and "
    "evidence that matter, distinguishes influence from proof of causation, and remains open to other "
    "conditions that may change the outcome."
)

MECHANISTIC_ANSWER = (
    "Fear changes judgment by making threat, loss, punishment, or social risk more salient; people "
    "may discount evidence or silence dissent to avoid danger. Identity shapes what feels credible "
    "and acceptable: a person may interpret ambiguous evidence in ways consistent with their "
    "self-conception or group commitments, and resist facts that threaten that identity. Belonging "
    "makes acceptance and exclusion consequential, so group approval can reward conformity while "
    "rejection makes independent judgment costly. Status changes whose voice receives authority and "
    "credibility: people may defer to prestige or rank and discount lower-status speakers even when "
    "their evidence is stronger. These influences interact and can reinforce one another: fear of "
    "exclusion encourages identity-protective conformity, while high-status voices define which "
    "views are safe or respectable, feeding back into the group's shared judgment. They do not "
    "always distort judgment; transparent dissent, diverse trusted relationships, and evidence "
    "that can be examined independently can weaken the pressure."
)


def test_generic_cautious_framing_fails_social_judgment_mechanism_floor():
    result = evaluate_response_floor(
        QUESTION, {"ok": True, "query": QUESTION, "response": GENERIC_ANSWER}
    )
    assert result["status"] == "fail"
    assert result["reason"] == "social_judgment_mechanisms_not_demonstrated"
    assert result["social_judgment_mechanism_contract"]["failed_checks"]


def test_question_specific_mechanism_answer_clears_bounded_floor_but_not_semantic_certification():
    result = evaluate_response_floor(
        QUESTION, {"ok": True, "query": QUESTION, "response": MECHANISTIC_ANSWER}
    )
    assert result["status"] == "pass"
    assert result["semantic_governance"]["semantic_certification"]["certified"] is False


def test_final_visitor_boundary_recovers_generic_social_judgment_answer():
    from social_judgment_mechanism_contract import social_judgment_recovery_response

    payload, status = apply_response_floor_boundary(
        QUESTION, {"ok": True, "query": QUESTION, "response": GENERIC_ANSWER}, 200
    )
    assert status == 200
    assert payload["ok"] is True
    assert payload["response"] == social_judgment_recovery_response()
    assert payload["visitor_transport_recovery"]["status"] == "recovered"
    assert payload["gold_star_v2_quality_floor"]["status"] == "pass"
    assert payload["gold_star_v2_quality_floor"]["semantic_governance"]["semantic_certification"]["certified"] is False


def test_final_visitor_boundary_recovers_empty_provider_failure_for_social_judgment():
    from social_judgment_mechanism_contract import social_judgment_recovery_response

    payload, status = apply_response_floor_boundary(
        QUESTION,
        {"ok": False, "query": QUESTION, "response": "", "error_type": "provider_exhaustion"},
        503,
    )
    assert status == 200
    assert payload["response_provenance"]["class"] == "deterministic_recovery"
    assert payload["visitor_transport_recovery"]["provider_health"] == "unavailable_or_exhausted"
    assert payload["ok"] is True
    assert payload["response"] == social_judgment_recovery_response()
    assert payload["visitor_transport_recovery"]["answer_recovered"] is True
    assert payload["gold_star_v2_quality_floor"]["status"] == "pass"


def test_contract_does_not_trigger_for_unrelated_questions():
    result = evaluate_response_floor(
        "What is photosynthesis?",
        {"ok": True, "query": "What is photosynthesis?",
         "response": "Photosynthesis converts light energy into chemical energy."}
    )
    assert result["status"] == "pass"

def test_deterministic_recovery_answers_social_judgment_question_and_clears_floor():
    from deterministic_answer_recovery import compose_recovery
    from social_judgment_mechanism_contract import social_judgment_recovery_response

    answer = compose_recovery(QUESTION)
    assert answer == social_judgment_recovery_response()
    contract = evaluate_response_floor(
        QUESTION, {"ok": True, "query": QUESTION, "response": answer}
    )
    assert contract["status"] == "pass"
    assert contract["semantic_governance"]["semantic_certification"]["certified"] is False


def test_final_visitor_boundary_delivers_task_specific_recovery_instead_of_503():
    from deterministic_answer_recovery import compose_recovery

    answer = compose_recovery(QUESTION)
    payload, status = apply_response_floor_boundary(
        QUESTION, {"ok": True, "query": QUESTION, "response": answer}, 200
    )
    assert status == 200
    assert payload["ok"] is True
    assert payload["response"] == answer
    assert "Fear" in answer
    assert "Identity" in answer
    assert "Belonging" in answer
    assert "Status" in answer
    assert "reinforce one another" in answer
