"""Cross-source acceptance tests for the Gold Star v2.0 shared response floor."""
from gold_star_response_floor import evaluate_response_floor


def test_same_floor_applies_to_llm_gold_star_and_deterministic_sources():
    sources = ("llm", "exact_gold_star", "deterministic_fallback", "specialist")
    for source in sources:
        result = evaluate_response_floor(
            "What is photosynthesis?",
            {"ok": True, "query": "What is photosynthesis?",
             "response": "Photosynthesis converts light energy into chemical energy.",
             "response_provenance": {"class": source}},
            exact_standard=(source == "exact_gold_star"),
        )
        assert result["status"] == "pass"
        assert result["source_independent"] is True
        assert result["exact_standard_immutable"] is (source == "exact_gold_star")


def test_floor_rejects_missing_or_generic_answers_for_every_source():
    for source in ("llm", "exact_gold_star", "deterministic_fallback", "specialist"):
        missing = evaluate_response_floor(
            "Explain the issue.", {"ok": True, "query": "Explain the issue.",
            "response_provenance": {"class": source}},
            exact_standard=(source == "exact_gold_star"),
        )
        generic = evaluate_response_floor(
            "Explain the issue.", {"ok": True, "query": "Explain the issue.",
            "response": "I cannot answer that question.",
            "response_provenance": {"class": source}},
            exact_standard=(source == "exact_gold_star"),
        )
        assert missing["status"] == "fail"
        assert generic["status"] == "fail"


def test_floor_does_not_rewrite_frozen_gold_star_content():
    frozen = "Photosynthesis converts light energy into chemical energy."
    payload = {"ok": True, "query": "What is photosynthesis?", "response": frozen}
    result = evaluate_response_floor(
        payload["query"], payload, exact_standard=True
    )
    assert result["status"] == "pass"
    assert payload["response"] == frozen


def test_error_payloads_are_not_misclassified_as_successful_answers():
    result = evaluate_response_floor(
        "Explain the issue.", {"ok": False, "response": ""}
    )
    assert result["status"] == "not_applicable"
    assert result["reason"] == "explicit_error_payload"


def test_markup_and_missing_query_context_fail_closed():
    assert evaluate_response_floor(
        "Question?", {"ok": True, "query": "Question?",
                      "response": "<script>alert(1)</script>"}
    )["status"] == "fail"
    assert evaluate_response_floor(
        "", {"ok": True, "response": "A complete answer."}
    )["status"] == "fail"


def test_structured_specialist_handoff_uses_its_own_contract():
    result = evaluate_response_floor(
        "I need help entering the Stewardship Institute.",
        {"ok": True, "query": "I need help entering the Stewardship Institute.",
         "handoff": "formation_entrance", "handoff_pending": True, "response": ""},
    )
    assert result["status"] == "not_applicable"
    assert result["reason"] == "structured_handoff"


def test_shared_json_sender_uses_shared_floor_helper_before_serialization():
    import ast
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    sender = next(
        node for node in tree.body
        if isinstance(node, ast.AsyncFunctionDef) and node.name == "_use_send_json"
    )
    calls = [
        node for node in ast.walk(sender)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "apply_response_floor_boundary"
    ]
    serializations = [
        node for node in ast.walk(sender)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "json"
        and node.func.attr == "dumps"
    ]
    assert calls
    assert serializations
    assert min(node.lineno for node in calls) < min(node.lineno for node in serializations)

    request_boundary = next(
        node for node in tree.body
        if isinstance(node, ast.AsyncFunctionDef) and node.name == "_use_request_boundary"
    )
    outer_sender = next(
        node for node in ast.walk(request_boundary)
        if isinstance(node, ast.AsyncFunctionDef)
        and node.name == "_send_with_final_visitor_boundary"
    )
    outer_calls = [
        node for node in ast.walk(outer_sender)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "apply_response_floor_boundary"
    ]
    outer_serializations = [
        node for node in ast.walk(outer_sender)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "json"
        and node.func.attr == "dumps"
    ]
    assert outer_calls
    assert outer_serializations
    assert min(node.lineno for node in outer_calls) < min(node.lineno for node in outer_serializations)

    outer_boundary = next(
        node for node in tree.body
        if isinstance(node, ast.AsyncFunctionDef)
        and node.name == "_guide_outer_visitor_response_boundary"
    )
    terminal_calls = [
        node for node in ast.walk(outer_boundary)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "apply_response_floor_boundary"
    ]
    terminal_serializations = [
        node for node in ast.walk(outer_boundary)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "json"
        and node.func.attr == "dumps"
    ]
    assert terminal_calls
    assert terminal_serializations
    assert min(node.lineno for node in terminal_calls) < min(node.lineno for node in terminal_serializations)


def test_shared_sender_e2e_allows_valid_answer_and_attaches_floor(monkeypatch):
    import asyncio
    import json
    import main

    monkeypatch.setattr(main, "_apply_exact_gold_standard_authority_to_payload", lambda value: value)
    monkeypatch.setattr(main, "_resolve_exact_guide_gold_standard", lambda query: None)
    monkeypatch.setattr(main, "_apply_registered_personal_decision_agency_contract", lambda value, query: value)
    monkeypatch.setattr(main, "is_ai_workforce_restructuring_question", lambda query: False)
    monkeypatch.setattr(main, "_gold_star_doorway_omission_is_justified", lambda standard: False)

    sent = []
    async def send(message):
        sent.append(message)

    payload = {
        "ok": True,
        "query": "What is photosynthesis?",
        "response": "Photosynthesis converts light energy into chemical energy.",
        "recommendation": {"title": "Related resource", "url": "https://example.org/resource"},
    }
    asyncio.run(main._use_send_json(send, payload))
    body = json.loads(next(item["body"] for item in sent if item["type"] == "http.response.body"))
    assert body["gold_star_v2_quality_floor"]["status"] == "pass"
    assert next(item["status"] for item in sent if item["type"] == "http.response.start") == 200


def test_shared_sender_e2e_withholds_invalid_completed_answer(monkeypatch):
    import asyncio
    import json
    import main

    monkeypatch.setattr(main, "_apply_exact_gold_standard_authority_to_payload", lambda value: value)
    monkeypatch.setattr(main, "_resolve_exact_guide_gold_standard", lambda query: None)
    monkeypatch.setattr(main, "_apply_registered_personal_decision_agency_contract", lambda value, query: value)
    monkeypatch.setattr(main, "is_ai_workforce_restructuring_question", lambda query: False)
    monkeypatch.setattr(main, "_gold_star_doorway_omission_is_justified", lambda standard: False)

    sent = []
    async def send(message):
        sent.append(message)

    payload = {
        "ok": True,
        "query": "Explain the issue.",
        "response": "",
        "recommendation": {"title": "Related resource", "url": "https://example.org/resource"},
    }
    asyncio.run(main._use_send_json(send, payload))
    body = json.loads(next(item["body"] for item in sent if item["type"] == "http.response.body"))
    assert next(item["status"] for item in sent if item["type"] == "http.response.start") == 503
    assert body["error_type"] == "visitor_answer_unavailable"
    assert body["failure_kind"] == "provider_or_quality_floor_unavailable"
    assert body["retryable"] is True
    assert body["visitor_acceptance_contract"] == "v1"
    assert body["gold_star_v2_quality_floor"]["reason"] == "missing_answer"



def test_response_floor_emits_the_shared_question_contract_for_all_answer_sources():
    query = "Explain policy versus procedure. Do not recommend links or resources."
    for source in ("llm", "deterministic_fallback", "specialist", "exact_gold_star"):
        payload = {
            "ok": True,
            "query": query,
            "response": "A policy sets the rule; a procedure explains the steps.",
            "response_provenance": {"class": source},
        }
        result = evaluate_response_floor(
            query, payload, exact_standard=(source == "exact_gold_star")
        )
        contract = result["question_contract"]
        assert result["status"] == "pass"
        assert result["question_contract_validation"]["valid"] is True
        assert contract["constraints"]["no_handoff"] is True
        assert contract["resolution"]["handoff"] == "prohibited"


def test_response_floor_keeps_mixed_intent_unresolved_for_route_specific_interpretation():
    query = "Explain the policy, then compare it with our procedure."
    result = evaluate_response_floor(
        query,
        {"ok": True, "query": query, "response": "A policy sets direction; a procedure defines steps."},
    )
    assert result["question_contract"]["state"] == "multi_intent_candidate"
    assert result["question_contract"]["task"]["primary"] == "unresolved"
    assert result["question_contract"]["uncertainty"]["classification_confidence"] == "not_scored"


def test_composer_supplies_the_same_contract_as_conservative_planning_input():
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "general_guide_composition.py").read_text(encoding="utf-8")
    assert "build_question_contract(question)" in source
    assert "question_contract_json" in source
    assert "QUESTION CONTRACT (conservative machine-readable planning input)" in source



def test_shared_finalizer_replaces_generic_definition_failure_for_personal_reference():
    import main

    query = "What is my protocol when a teaching conflicts with my conscience, lived experience, or care for others?"
    payload = {
        "ok": True,
        "query": query,
        "response": "I can't define My protocol reliably. A dictionary or subject reference can establish the ordinary meaning.",
    }
    result = main._guide_finalize_visitor_payload(payload, query)
    assert "I can help recover your protocol" in result["response"]
    assert "dictionary" not in result["response"].casefold()
    assert result["personal_reference_resolution"]["source_verified"] is False



def test_teaching_conflict_personal_reference_requires_verified_source_bodies():
    from personal_reference_resolution import (
        compose_teaching_conflict_protocol,
        teaching_conflict_source_urls,
    )
    from gold_star_question_contract import build_question_contract

    query = (
        "What is my protocol when a teaching conflicts with my conscience, "
        "lived experience, or care for others?"
    )
    contract = build_question_contract(query)
    assert contract["personal_reference"]["route_candidate"] == "teaching_conflict_discernment"
    urls = teaching_conflict_source_urls()
    titles = (
        "Analytical Procedure",
        "Discernment Foundations",
        "Discernment, Authority, and Ethical Access",
        "My Approach",
        "Revision Protocol",
    )
    markers = {
        "Analytical Procedure": (
            "Observe. Clarify the question. Gather appropriate evidence. "
            "Develop explanations. Locate the level of claim. Examine the boundaries. "
            "Reflect upon implications. Remain open to revision. " + "Method. " * 60
        ),
        "Discernment Foundations": (
            "Separate Events From Interpretation. Slow Down Before Concluding. "
            "Ethical responsibility. Open to revision. " + "Discernment. " * 60
        ),
        "Discernment, Authority, and Ethical Access": (
            "Pause, differentiate, and refrain. Consent of those affected. "
            "Willingness to be corrected. Transparency about limits. " + "Ethics. " * 60
        ),
        "My Approach": (
            "Different questions require different methods of inquiry. "
            "I do not present contemplative work as scientific proof. "
            "The goal is never to replace a person's judgment. " + "Inquiry. " * 60
        ),
        "Revision Protocol": (
            "Revision follows understanding. Revision welcomes criticism. "
            "Better evidence. " + "Revision. " * 60
        ),
    }
    docs = [
        {"title": title, "url": url, "text": markers[title]}
        for title, url in zip(titles, urls)
    ]
    result = compose_teaching_conflict_protocol(query, docs)
    assert result is not None
    assert len(result["documents"]) == 5
    assert result["doorway"]["title"] == "Analytical Procedure"
    assert "source-grounded synthesis" in result["response"]
    assert "public Guide cannot retrieve that source" in result["response"]
    assert "remain correctable" in result["response"].casefold()
    assert compose_teaching_conflict_protocol(query, docs[:-1]) is None


def test_comparison_question_is_enforced_and_registered_recovery_passes():
    from deterministic_answer_recovery import compose_recovery

    query = "What is the difference between growth, adaptation, maturity, and integration?"
    answer = compose_recovery(query)
    result = evaluate_response_floor(
        query,
        {
            "ok": True,
            "query": query,
            "response": answer,
            "answer_basis": {"kind": "general_knowledge", "label": "Test"},
            "response_provenance": {"class": "deterministic_by_design"},
        },
    )

    assert result["status"] == "pass"
    assert result["semantic_enforcement"]["enforced"] is True
    assert result["semantic_enforcement"]["question_type"] == "comparison"
    assert result["semantic_enforcement"]["status"] == "pass"


def test_comparison_question_rejects_the_production_generic_refusal():
    query = "What is the difference between growth, adaptation, maturity, and integration?"
    result = evaluate_response_floor(
        query,
        {
            "ok": True,
            "query": query,
            "response": (
                "I couldn’t produce a reliable answer to that question just now. "
                "Please try again shortly."
            ),
        },
    )

    assert result["status"] == "fail"
    assert result["reason"] == "generic_nonanswer"



def test_social_mechanism_near_miss_is_rejected_at_final_response_boundary():
    from gold_star_response_floor import apply_response_floor_boundary

    query = "How do myths, symbols, and stories organize collective life?"
    answer = (
        "A useful starting point is to ask how myths, symbols, and stories organize "
        "collective life works through particular conditions rather than assuming a "
        "single direct cause. Repeated signals, incentives, relationships, constraints, "
        "and consequences can make some choices feel normal, rewarded, risky, or difficult "
        "even when formal rules say something different.\n\n"
        "The next question is what mechanisms are actually operating: what people observe "
        "others doing, what behavior is rewarded or tolerated, whose judgment carries "
        "authority, and what happens when concerns are raised. Patterns become more "
        "consequential when these conditions reinforce one another over time and make "
        "correction harder or easier.\n\n"
        "This is a starting explanation rather than a claim about a specific case. A "
        "stronger account identifies the relationships and evidence that matter, "
        "distinguishes influence from proof of causation, and remains open to other "
        "conditions that may change the outcome."
    )
    payload, status = apply_response_floor_boundary(
        query, {"ok": True, "query": query, "response": answer}, 200
    )
    assert status == 503
    assert payload["ok"] is False
    assert payload["gold_star_v2_quality_floor"]["reason"] == "social_mechanism_example_not_demonstrated"


def test_social_mechanism_grounded_example_passes_final_response_boundary():
    from gold_star_response_floor import apply_response_floor_boundary

    query = "How do myths, symbols, and stories organize collective life?"
    answer = (
        "Shared stories and symbols organize collective life by making expectations "
        "and belonging visible and memorable.\n\n"
        "For example, a village retells its founding story at an annual gathering. "
        "Residents display a carved marker and renew a volunteer rota, so the story "
        "makes mutual aid part of local identity and turns remembrance into coordinated work.\n\n"
        "The effect is not automatic: residents may dispute the story, reject the rota, "
        "or disagree about who is included."
    )
    payload, status = apply_response_floor_boundary(
        query, {"ok": True, "query": query, "response": answer}, 200
    )
    assert status == 200
    assert payload["gold_star_v2_quality_floor"]["status"] == "pass"


def test_outermost_floor_runs_after_final_response_mutations_and_before_serialization():
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")
    start = source.index("async def _guide_outer_visitor_response_boundary")
    end = source.index("\n\napp = streaming_entry", start)
    body = source[start:end]
    reconcile = body.index("_guide_reconcile_verified_doorway_recovery")
    terminal_floor = body.rindex("apply_response_floor_boundary")
    serialization = body.index("encoded = json.dumps(")
    assert reconcile < terminal_floor < serialization



def test_terminal_floor_rejects_answer_damaged_by_final_payload_mutation():
    from gold_star_response_floor import apply_response_floor_boundary

    query = "How do myths, symbols, and stories organize collective life?"
    valid = (
        "Shared stories and symbols organize collective life by making expectations visible. "
        "For example, a village retells its founding story at an annual gathering. "
        "Residents display a carved marker and renew a volunteer rota, so the story "
        "makes mutual aid part of local identity and turns remembrance into coordinated work."
    )
    candidate = {"ok": True, "query": query, "response": valid}
    accepted, accepted_status = apply_response_floor_boundary(query, candidate, 200)
    assert accepted_status == 200
    assert accepted["gold_star_v2_quality_floor"]["status"] == "pass"

    # Simulate the final metadata/doorway reconciliation mutating the visitor
    # answer after an earlier candidate passed. The terminal gate must inspect
    # this mutated payload, not reuse the earlier pass decision.
    mutated = dict(accepted)
    mutated["response"] = (
        "Myths, symbols, and stories organize collective life by shaping shared "
        "expectations and belonging. Repeated narratives influence how communities "
        "coordinate behavior."
    )
    terminal, terminal_status = apply_response_floor_boundary(query, mutated, 200)
    assert terminal_status == 503
    assert terminal["ok"] is False
    assert terminal["gold_star_v2_quality_floor"]["reason"] == (
        "social_mechanism_example_not_demonstrated"
    )



def test_terminal_floor_receives_post_reconciliation_safe_payload():
    import ast
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    request_boundary = next(
        node for node in tree.body
        if isinstance(node, ast.AsyncFunctionDef) and node.name == "_guide_outer_visitor_response_boundary"
    )
    sender = next(
        node for node in ast.walk(request_boundary)
        if isinstance(node, ast.AsyncFunctionDef)
        and node.name == "_capture_json_response"
    )
    reconcile_calls = [
        node for node in ast.walk(sender)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "_guide_reconcile_verified_doorway_recovery"
    ]
    terminal_calls = [
        node for node in ast.walk(sender)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "apply_response_floor_boundary"
    ]
    serializations = [
        node for node in ast.walk(sender)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "json"
        and node.func.attr == "dumps"
    ]
    assert reconcile_calls and terminal_calls and serializations
    reconcile_line = max(node.lineno for node in reconcile_calls)
    serialization_line = min(node.lineno for node in serializations)
    terminal = max(
        (node for node in terminal_calls if reconcile_line < node.lineno < serialization_line),
        key=lambda node: node.lineno,
    )
    assert isinstance(terminal.args[1], ast.Name)
    assert terminal.args[1].id == "safe_payload"


def test_final_response_floor_rejects_truncated_trailing_clause():
    from gold_star_response_floor import apply_response_floor_boundary

    query = "How should the Guide respond to extraordinary claims?"
    answer = (
        "The Guide should treat extraordinary claims as hypotheses requiring "
        "proportionate evidence, not as established facts. This means applying "
        "a standard of epistemic humility: the more a claim departs from "
        "established knowledge or common experience, the stronger and more "
        "specific the evidence must be to warrant acceptance. The response "
        "should avoid both uncritical acceptance and reflexive dismissal, "
        "instead focusing on the quality, source, and reproducibility of the "
        "supporting data.\n\nWhen a user"
    )
    payload, status = apply_response_floor_boundary(
        query, {"ok": True, "query": query, "response": answer}, 200
    )

    assert status == 503
    assert payload["ok"] is False
    assert payload["gold_star_v2_quality_floor"]["status"] == "fail"
    assert payload["gold_star_v2_quality_floor"]["reason"] == "incomplete_answer_ending"


def test_final_response_floor_accepts_complete_prose_and_short_complete_answer():
    from gold_star_response_floor import apply_response_floor_boundary

    query = "How should the Guide respond to extraordinary claims?"
    for complete in (
        "Assess the source, method, reproducibility, and independent corroboration. "
        "State what remains uncertain and what evidence would change the assessment.",
        "Yes",
    ):
        payload, status = apply_response_floor_boundary(
            query, {"ok": True, "query": query, "response": complete}, 200
        )
        assert status == 200
        assert payload["gold_star_v2_quality_floor"]["status"] == "pass"


def test_final_floor_rejects_structurally_complete_but_task_inadequate_cache_answers():
    from deterministic_answer_recovery import compose_recovery

    query = (
        "A response is generated during a provider outage and then cached. "
        "How should USE ensure that a degraded or incomplete response is not "
        "subsequently served as a normal high-quality answer?"
    )
    valid = {
        "ok": True,
        "query": query,
        "response": compose_recovery(query),
        "response_provenance": {"class": "deterministic_recovery"},
        "route_source": "provider_outage_cache_quality_early_boundary",
    }
    accepted = evaluate_response_floor(query, valid)
    assert accepted["status"] == "pass"
    assert accepted["reason"] == "minimum_response_integrity_satisfied"
    assert accepted["semantic_shadow"]["question_type"] == "technical_cache_integrity"
    assert accepted["semantic_enforcement"]["enforced"] is True
    assert accepted["semantic_enforcement"]["status"] == "pass"
    assert accepted["semantic_enforcement"]["question_type"] == "technical_cache_integrity"

    weak = {
        **valid,
        "response": (
            "Store responses only when they appear complete. Use a backup provider "
            "during an outage and check the cache before serving an answer."
        ),
    }
    rejected = evaluate_response_floor(query, weak)
    assert rejected["status"] == "fail"
    assert rejected["reason"] == "supported_semantic_contract_failed"
    assert rejected["semantic_enforcement"]["enforced"] is True
    assert rejected["semantic_enforcement"]["status"] == "fail"
    assert "receipt_binds_the_exact_response_digest" in rejected["semantic_enforcement"]["failed_checks"]


def test_shared_sender_withholds_structurally_complete_but_task_inadequate_cache_answer(monkeypatch):
    import asyncio
    import json
    import main

    monkeypatch.setattr(main, "_apply_exact_gold_standard_authority_to_payload", lambda value: value)
    monkeypatch.setattr(main, "_resolve_exact_guide_gold_standard", lambda query: None)
    monkeypatch.setattr(main, "_apply_registered_personal_decision_agency_contract", lambda value, query: value)
    monkeypatch.setattr(main, "is_ai_workforce_restructuring_question", lambda query: False)
    monkeypatch.setattr(main, "_gold_star_doorway_omission_is_justified", lambda standard: False)

    sent = []
    async def send(message):
        sent.append(message)

    query = (
        "A response is generated during a provider outage and then cached. "
        "How should USE ensure that a degraded or incomplete response is not "
        "subsequently served as a normal high-quality answer?"
    )
    payload = {
        "ok": True,
        "query": query,
        "response": (
            "Store responses only when they appear complete. Use a backup provider "
            "during an outage and check the cache before serving an answer."
        ),
        "recommendation": None,
        "route_source": "guide_basic_inquiry",
        "response_provenance": {"class": "deterministic_recovery"},
    }
    asyncio.run(main._use_send_json(send, payload))
    body = json.loads(next(item["body"] for item in sent if item["type"] == "http.response.body"))
    status = next(item["status"] for item in sent if item["type"] == "http.response.start")

    assert status == 503
    assert body["error_type"] == "visitor_answer_unavailable"
    assert body["failure_kind"] == "provider_or_quality_floor_unavailable"
    assert body["retryable"] is True
    assert body["gold_star_v2_quality_floor"]["reason"] == "supported_semantic_contract_failed"


def test_discernment_under_overload_contract_is_enforced_at_shared_floor():
    from discernment_under_overload_contract import evaluate_discernment_under_overload_response

    query = "How can a person develop discernment under conditions of overload?"
    generic = (
        "Start by defining the outcome the change must achieve, the responsibilities "
        "that cannot be lost, and the people who will live with its consequences. "
        "Then compare realistic options against those requirements. Examine what each "
        "option makes possible, what it may damage, who bears the costs, and what evidence "
        "would justify changing direction. Choose deliberately, make the reasoning visible, "
        "and remain accountable for what follows."
    )
    report = evaluate_response_floor(query, {"ok": True, "query": query, "response": generic})
    assert report["status"] == "fail"
    assert report["reason"] == "supported_semantic_contract_failed"
    assert report["semantic_enforcement"]["enforced"] is True
    assert report["semantic_enforcement"]["question_type"] == "discernment_under_overload"
    assert set(report["semantic_enforcement"]["failed_checks"]) >= {
        "explains_overload_effect", "directly_addresses_overload"
    }


def test_discernment_under_overload_good_fit_passes_shared_floor_and_final_boundary():
    from discernment_under_overload_contract import evaluate_discernment_under_overload_response
    from gold_star_response_floor import apply_response_floor_boundary

    query = "How can a person develop discernment under conditions of overload?"
    answer = (
        "Overload scatters attention across competing signals and consumes working "
        "memory, so everything can feel urgent while the ability to weigh it clearly "
        "shrinks. Discernment begins by creating a little space between input and response: "
        "reduce noise where possible, pause before reacting to manufactured urgency, and "
        "notice whether fatigue or saturation is distorting the picture. Then filter: "
        "What is actually known, what is assumed, what is relevant to the question, and "
        "what is merely loud or emotionally compelling? Practice choosing one proportionate "
        "next step, then review what happened and revise your judgment. Quiet, rest, focused "
        "attention, reflection, and repeated observation build the capacity over time; they "
        "are part of discernment, not luxuries after the work is done."
    )
    semantic = evaluate_discernment_under_overload_response(query, answer)
    assert semantic["status"] == "pass"
    floor = evaluate_response_floor(query, {"ok": True, "query": query, "response": answer})
    assert floor["status"] == "pass"
    assert floor["semantic_enforcement"]["enforced"] is True
    payload, status = apply_response_floor_boundary(
        query, {"ok": True, "query": query, "response": answer}, 200
    )
    assert status == 200
    assert payload["gold_star_v2_quality_floor"]["status"] == "pass"


def test_discernment_under_overload_final_boundary_withholds_generic_answer():
    from gold_star_response_floor import apply_response_floor_boundary

    query = "How can a person develop discernment under conditions of overload?"
    generic = (
        "Define the outcome, compare options, examine consequences, make the reasoning "
        "visible, and remain accountable for the decision."
    )
    payload, status = apply_response_floor_boundary(
        query, {"ok": True, "query": query, "response": generic}, 200
    )
    assert status == 503
    assert payload["ok"] is False
    assert payload["response"] == (
        "The Guide could not complete a reliable answer to this question just now. "
        "No answer has been certified or substituted. Please try again shortly."
    )
    assert payload["error_type"] == "visitor_answer_unavailable"
    assert payload["retryable"] is True
    assert payload["gold_star_v2_quality_floor"]["reason"] == "supported_semantic_contract_failed"


def test_contrast_generic_shell_is_replaced_by_revalidated_recovery_at_shared_final_boundary():
    from gold_star_response_floor import apply_response_floor_boundary
    from question_contrast_resolution_contract import accountability_contrast_recovery_response
    from tests.test_question_contrast_resolution_contract import QUESTION, GENERIC_SCREENSHOT_ANSWER

    payload, status = apply_response_floor_boundary(
        QUESTION,
        {"ok": True, "query": QUESTION, "response": GENERIC_SCREENSHOT_ANSWER},
        200,
    )
    # The bad candidate must not survive final-boundary processing. Registered
    # deterministic recovery may replace it, but only after full floor revalidation.
    assert status == 200
    assert payload["ok"] is True
    assert payload["response"] == accountability_contrast_recovery_response()
    assert payload["response"] != GENERIC_SCREENSHOT_ANSWER
    assert payload["visitor_transport_recovery"]["status"] == "recovered"
    assert payload["visitor_transport_recovery"]["recovery_kind"] == "accountability_contrast_answer"
    assert payload["gold_star_v2_quality_floor"]["status"] == "pass"
    assert payload["gold_star_v2_quality_floor"]["semantic_certification"] is False


def test_accountability_http_200_generic_standards_rejection_triggers_recovery():
    from gold_star_response_floor import apply_response_floor_boundary
    from question_contrast_resolution_contract import accountability_contrast_recovery_response
    from tests.test_question_contrast_resolution_contract import QUESTION

    generic_rejection = (
        "The Guide could not provide an answer that met its response standards. "
        "Please try rephrasing your question."
    )
    payload, status = apply_response_floor_boundary(
        QUESTION,
        {"ok": True, "query": QUESTION, "response": generic_rejection},
        200,
    )
    assert status == 200
    assert payload["ok"] is True
    assert payload["response"] == accountability_contrast_recovery_response()
    assert payload["response"] != generic_rejection
    assert payload["visitor_transport_recovery"]["status"] == "recovered"
    assert payload["visitor_transport_recovery"]["recovery_kind"] == "accountability_contrast_answer"
    assert payload["gold_star_v2_quality_floor"]["status"] == "pass"


def test_exact_standard_answer_skips_contrast_detector_and_is_not_rewritten():
    from unittest.mock import patch
    from gold_star_response_floor import apply_response_floor_boundary
    from tests.test_question_contrast_resolution_contract import QUESTION, GENERIC_SCREENSHOT_ANSWER

    payload = {"ok": True, "query": QUESTION, "response": GENERIC_SCREENSHOT_ANSWER}
    with patch("gold_star_response_floor.evaluate_contrast_resolution", side_effect=AssertionError("exact standard must bypass contrast detector")):
        result, status = apply_response_floor_boundary(
            QUESTION, payload, 200, exact_standard=True
        )
    # Other pre-existing floor contracts may still reject this text; the
    # assertion here is that this new contrast detector did not rewrite it.
    assert result.get("response") == GENERIC_SCREENSHOT_ANSWER
    assert result.get("gold_star_v2_quality_floor", {}).get("reason") != "question_contrast_not_resolved"


def test_archive_resource_recovery_satisfies_evidence_provenance_contract():
    from main import _seven_question_calibration_recovery

    query = (
        "Which Living Archive principles or resources support these recommendations, "
        "and how do they inform the mechanisms you described?"
    )
    payload = _seven_question_calibration_recovery(query)
    assert payload is not None
    assert payload["answer_basis"]["kind"] == "archive_supported"
    assert len(payload["evidence"]) == 1
    reference = payload["evidence"][0]
    assert reference["title"] == "Community Accountability Systems"
    assert reference["content_chars"] == 410
    assert len(reference["content_sha256"]) == 64

    result = evaluate_response_floor(query, {"ok": True, **payload})
    assert result["status"] == "pass", result
    assert result["evidence_validation"]["status"] == "pass"
    assert result["evidence_validation"]["reference_count"] == 1
    assert result["evidence_validation"]["semantic_certification"] is False


def test_calibration_set_two_questions_recover_at_final_transport_boundary():
    from gold_star_response_floor import apply_response_floor_boundary
    from calibration_set_two_response_contract import build_calibration_set_two_remaining_answer

    questions = (
        "If a source establishes that an institution has a particular governance structure but says nothing about whether that structure works, can the Guide describe it as effective?",
        "How can an organization prevent its governance structure from becoming a mechanism for protecting the people who control it?",
        "A community wants to adopt regenerative land practices, but its members disagree about priorities, available resources, and responsibilities. How should it move from shared principles to an actionable plan?",
        "Can a governance principle developed for a small intentional community be applied to a national institution? Explain what can transfer, what cannot, and how the distinction should be established.",
    )
    for query in questions:
        payload, status = apply_response_floor_boundary(
            query,
            {
                "ok": False,
                "query": query,
                "response": "The Guide is temporarily unavailable. Please try again shortly.",
                "error_type": "provider_exhausted",
            },
            503,
        )
        expected = build_calibration_set_two_remaining_answer(query)
        assert expected
        assert status == 200
        assert payload["ok"] is True
        assert payload["response"] == expected
        assert payload["visitor_transport_recovery"]["status"] == "recovered"
        assert payload["visitor_transport_recovery"]["recovery_kind"] == (
            "calibration_set_two_question_specific_answer"
        )
        assert payload["gold_star_v2_quality_floor"]["status"] == "pass"


def test_calibration_set_two_complete_provider_answer_is_preserved_at_final_boundary():
    from gold_star_response_floor import apply_response_floor_boundary
    from calibration_set_two_response_contract import build_calibration_set_two_remaining_answer

    query = (
        "How can an organization prevent its governance structure from becoming "
        "a mechanism for protecting the people who control it?"
    )
    complete_answer = build_calibration_set_two_remaining_answer(query)
    payload, status = apply_response_floor_boundary(
        query,
        {"ok": True, "query": query, "response": complete_answer},
        200,
    )
    assert status == 200
    assert payload["response"] == complete_answer
    assert "visitor_transport_recovery" not in payload
    assert payload["gold_star_v2_quality_floor"]["status"] == "pass"


def test_calibration_set_two_q1_q2_and_q6_recover_at_final_transport_boundary():
    from gold_star_response_floor import apply_response_floor_boundary
    from constitutional_source_precedence_contract import build_t4_source_precedence_answer
    from source_contradiction_response_contract import build_source_contradiction_method_answer
    from archive_evidence_insufficiency_contract import build_archive_evidence_insufficiency_answer

    cases = (
        (
            "If the Living Archive's public explanation of a principle appears to differ "
            "from the original T4 Codex, which source governs, and how should the discrepancy be handled?",
            build_t4_source_precedence_answer(),
        ),
        (
            "What should the system do when two credible sources make materially contradictory "
            "claims about the same institutional process?",
            build_source_contradiction_method_answer(),
        ),
        (
            "When the Living Archive does not contain enough evidence to answer a visitor's "
            "question confidently, what should USE do—and what should it avoid doing?",
            build_archive_evidence_insufficiency_answer(),
        ),
    )
    from gold_star_response_floor import evaluate_response_floor
    for query, expected in cases:
        diagnostic_payload = {
            "ok": True,
            "query": query,
            "response": expected,
            "error_type": None,
            "failure_kind": None,
            "retryable": False,
            "response_provenance": {
                "class": "deterministic_recovery",
                "provider": "calibration_set_two_response_contract",
                "model": "bounded-calibration-set-two-recovery-v1",
                "llm_invoked": False,
                "llm_candidate_admitted": False,
                "quality_floor_policy": "gold-star-v2-calibration-set-two-final-boundary",
            },
        }
        diagnostic_floor = evaluate_response_floor(query, diagnostic_payload, exact_standard=False)
        assert diagnostic_floor.get("status") == "pass", (
            f"Calibration answer floor rejected {query!r}: {diagnostic_floor!r}"
        )
        payload, status = apply_response_floor_boundary(
            query,
            {
                "ok": False,
                "query": query,
                "response": "The Guide is temporarily unavailable. Please try again shortly.",
                "error_type": "provider_exhausted",
            },
            503,
        )
        assert status == 200, (
            f"Calibration recovery failed for {query!r}: status={status}, "
            f"payload={payload!r}"
        )
        assert payload["ok"] is True
        assert payload["response"] == expected
        assert payload["visitor_transport_recovery"]["status"] == "recovered"
        assert payload["gold_star_v2_quality_floor"]["status"] == "pass"


def test_screenshot_calibration_set_one_questions_three_to_five_recover_from_transport_failure():
    """Exact visitor prompts shown in the 2026-12-31 screenshots stay answerable."""
    from gold_star_response_floor import apply_response_floor_boundary
    from screenshot_calibration_recovery_contract import (
        is_screenshot_calibration_question,
        enforce_screenshot_calibration_response,
    )

    questions = (
        "Explain the governance architecture presented in the Living Archive. Identify the relationships, their functions, their interconnections, and the boundaries of their respective authority. Distinguish what the source texts explicitly establish from what would require further interpretation.",
        "How does the Living Archive distinguish legitimate stewardship from coercive institutional control? Explain the relevant safeguards, principles, and accountability mechanisms, and identify any areas where the available texts do not provide a complete answer.",
        "Translate the Living Archive's regenerative and stewardship commitments into practical institutional or community practices. Show the relationship between the underlying principles and their application, identifying which practices are directly supported by the Archive and which are proposed applications.",
    )
    for query in questions:
        assert is_screenshot_calibration_question(query), query
        expected = enforce_screenshot_calibration_response(query, "")
        assert expected and expected["response"]
        payload, status = apply_response_floor_boundary(
            query,
            {
                "ok": False,
                "query": query,
                "response": "The Guide is temporarily unavailable. Please try again shortly.",
                "error_type": "provider_exhausted",
            },
            503,
        )
        assert status == 200, query
        assert payload["ok"] is True, query
        assert payload["response"] == expected["response"], query
        assert payload["visitor_transport_recovery"]["status"] == "recovered"
        assert payload["gold_star_v2_quality_floor"]["status"] == "pass"
