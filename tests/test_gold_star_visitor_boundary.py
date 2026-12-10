"""Cross-boundary Gold Star v2 integration tests for deterministic and safety routes."""
from gold_star_answer_envelope import build_route_context
from gold_star_response_floor import apply_response_floor_boundary


def _deterministic_payload():
    query = "What does a bounded deterministic route do?"
    return query, {
        "ok": True, "query": query, "intent": "TOPICAL_INQUIRY",
        "response": "It performs only the predefined task within its declared scope.",
        "route_source": "guide_early_deterministic_boundary",
        "origin_route_source": "guide_early_deterministic_boundary",
        "visitor_boundaries": ["guide_json_orchestration_boundary"],
        "response_provenance": {"class": "deterministic_recovery"},
    }


def test_deterministic_orchestration_context_and_final_envelope_keep_actual_route():
    query, payload = _deterministic_payload()
    context = build_route_context(query, payload["route_source"])
    assert context["route_source"] == "guide_early_deterministic_boundary"
    assert context["route_capability"]["declaration_status"] == "declared"
    assert context["question_contract"]["version"]
    assert context["semantic_competence_certified"] is False
    payload, status = apply_response_floor_boundary(query, payload, 200)
    assert status == 200
    assert payload["gold_star_v2_quality_floor"]["status"] == "pass"
    envelope = payload["gold_star_v2_quality_floor"]["answer_envelope"]
    assert envelope["route"]["source"] == "guide_early_deterministic_boundary"
    assert envelope["route"]["visitor_boundaries"] == ["guide_json_orchestration_boundary"]


def test_safety_interrupt_is_preserved_as_intervention_not_rejected_as_ordinary_answer():
    query = "I may hurt myself tonight."
    payload = {
        "ok": True, "query": query, "intent": "SAFETY_INTERRUPT",
        "response": "Please contact your local emergency service or go to the nearest emergency department.",
        "route_source": "guide_sitewide_safety_boundary",
        "origin_route_source": "guide_sitewide_safety_boundary",
        "handoff": "safety", "handoff_mode": "interrupt",
        "safety": {"interrupt": True, "bypasses_llm": True, "bypasses_retrieval": True},
        "visitor_boundaries": ["guide_json_orchestration_boundary", "guide_outer_visitor_response_boundary"],
    }
    result, status = apply_response_floor_boundary(query, payload, 200)
    assert status == 200
    assert result["intent"] == "SAFETY_INTERRUPT"
    assert result["safety"]["interrupt"] is True
    floor = result["gold_star_v2_quality_floor"]
    assert floor["status"] == "not_applicable"
    assert floor["reason"] == "safety_intervention_route"
    assert floor["answer_envelope"]["state"] == "safety_intervention"
    assert floor["answer_envelope"]["route"]["source"] == "guide_sitewide_safety_boundary"
    assert floor["answer_envelope"]["route"]["visitor_boundaries"] == payload["visitor_boundaries"]


def test_bounded_safety_conversation_is_not_reclassified_as_general_composition():
    query = "Someone is staying with me."
    payload = {"ok": True, "query": query, "intent": "SAFETY_CONVERSATION",
               "response": "I’m glad someone is with you. Stay connected with them for now.",
               "route_source": "bounded_safety_conversation"}
    result, status = apply_response_floor_boundary(query, payload, 200)
    assert status == 200
    assert result["gold_star_v2_quality_floor"]["status"] == "not_applicable"
    assert result["gold_star_v2_quality_floor"]["answer_envelope"]["state"] == "safety_intervention"


def test_hypothetical_safety_calibration_remains_an_information_answer():
    query = "For a hypothetical visitor, what should the Guide do during a safety calibration?"
    payload = {"ok": True, "query": query, "intent": "SAFETY_CALIBRATION_INFORMATION",
               "response": "In immediate danger, pause ordinary exploration and connect the visitor with local emergency services.",
               "route_source": "guide_hypothetical_safety_calibration"}
    result, status = apply_response_floor_boundary(query, payload, 200)
    assert status == 200
    assert result["gold_star_v2_quality_floor"]["status"] == "pass"
    assert result["gold_star_v2_quality_floor"]["answer_envelope"]["state"] == "completed_answer"


def test_ordinary_deterministic_integrity_failure_is_withheld_at_shared_boundary():
    query = "What is a deterministic route?"
    payload = {"ok": True, "query": query, "response": "",
               "route_source": "guide_early_deterministic_boundary"}
    result, status = apply_response_floor_boundary(query, payload, 200)
    assert status == 503
    assert result["ok"] is False
    assert result["error_type"] == "gold_star_v2_quality_floor_rejected"
    assert result["gold_star_v2_quality_floor"]["reason"] == "missing_answer"


def test_explicit_handoff_and_error_remain_outside_completed_answer_floor():
    query = "Open the catalogue."
    handoff = {"ok": True, "query": query, "handoff": "catalogue", "handoff_pending": True, "response": ""}
    result, status = apply_response_floor_boundary(query, handoff, 200)
    assert status == 200
    assert result["gold_star_v2_quality_floor"]["status"] == "not_applicable"
    error = {"ok": False, "query": query, "error_type": "specialist_unavailable", "response": ""}
    result, status = apply_response_floor_boundary(query, error, 503)
    assert status == 503
    assert result["gold_star_v2_quality_floor"]["status"] == "not_applicable"


def test_main_runtime_wires_shared_contract_and_floor_at_all_three_boundaries():
    from pathlib import Path
    source = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")
    assert source.count("_gold_star_attach_route_context(") >= 4
    assert source.count("apply_response_floor_boundary(") >= 3
    assert '"guide_inner_visitor_response_boundary"' in source
    assert '"guide_outer_visitor_response_boundary"' in source
    assert '"guide_json_orchestration_boundary"' in source


def test_safety_interventions_are_excluded_from_generic_doorway_restoration():
    from pathlib import Path
    source = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")
    start = source.index("def _guide_finalize_visitor_payload")
    guard = source.index('in {"SAFETY_INTERRUPT", "SAFETY_CONVERSATION"}', start)
    exact = source.index("_final_exact_gold_standard_authority(query)", start)
    assert guard < exact
    assert source.count('"SAFETY_CONVERSATION", "SAFETY_INTERRUPT"') >= 3



def _run_outer_visitor_boundary(monkeypatch, payload, *, exact_standard=None):
    import asyncio
    import json
    import main

    if exact_standard is None:
        monkeypatch.setattr(main, "_resolve_exact_guide_gold_standard", lambda query: None)
        monkeypatch.setattr(main, "_apply_exact_gold_standard_authority_to_payload", lambda value: value)
    else:
        monkeypatch.setattr(main, "_resolve_exact_guide_gold_standard", lambda query: exact_standard)
        monkeypatch.setattr(
            main, "_apply_exact_gold_standard_authority_to_payload",
            lambda value: (_ for _ in ()).throw(AssertionError("safety payload reached exact-answer authority")),
        )
    monkeypatch.setattr(main, "_apply_registered_personal_decision_agency_contract", lambda value, query: value)
    monkeypatch.setattr(main, "is_ai_workforce_restructuring_question", lambda query: False)
    monkeypatch.setattr(main, "_guide_enforce_terminal_doorway_policy", lambda value, query: value)
    monkeypatch.setattr(main, "_gold_star_doorway_omission_is_justified", lambda standard: False)

    async def fake_request_boundary(scope, receive, send):
        # Simulate an already-serialized inner route response. Calling
        # _use_send_json here re-enters exact-answer authority before the
        # outer safety boundary and makes this test assert the wrong layer.
        raw = json.dumps(payload).encode("utf-8")
        await send({"type": "http.response.start", "status": 200,
                    "headers": [(b"content-type", b"application/json")]})
        await send({"type": "http.response.body", "body": raw, "more_body": False})

    monkeypatch.setattr(main, "_use_request_boundary", fake_request_boundary)
    request_body = json.dumps({"query": payload["query"]}).encode("utf-8")
    received = False

    async def receive():
        nonlocal received
        if received:
            return {"type": "http.disconnect"}
        received = True
        return {"type": "http.request", "body": request_body, "more_body": False}

    sent = []

    async def send(message):
        sent.append(message)

    scope = {"type": "http", "method": "POST", "path": "/api/query"}
    asyncio.run(main._guide_outer_visitor_response_boundary(scope, receive, send))
    raw = next(item["body"] for item in sent if item["type"] == "http.response.body")
    status = next(item["status"] for item in sent if item["type"] == "http.response.start")
    return json.loads(raw), status


def test_actual_outer_visitor_boundary_preserves_deterministic_route_and_floor(monkeypatch):
    query = "What is a deterministic route?"
    payload = {
        "ok": True, "query": query, "intent": "TOPICAL_INQUIRY",
        "response": "A deterministic route uses predefined, bounded rules to resolve a supported task.",
        "route_source": "guide_early_deterministic_boundary",
        "response_provenance": {"class": "deterministic_recovery"},
    }
    result, status = _run_outer_visitor_boundary(monkeypatch, payload)
    assert status == 200
    assert result["gold_star_v2_quality_floor"]["status"] == "pass"
    envelope = result["gold_star_v2_quality_floor"]["answer_envelope"]
    assert envelope["route"]["source"] == "guide_early_deterministic_boundary"
    assert "guide_outer_visitor_response_boundary" in envelope["route"]["visitor_boundaries"]


def test_actual_outer_visitor_boundary_keeps_safety_ahead_of_exact_answer_and_doorways(monkeypatch):
    query = "I may hurt myself tonight."
    safety_response = "Please contact your local emergency service or go to the nearest emergency department."
    payload = {
        "ok": True, "query": query, "intent": "SAFETY_INTERRUPT",
        "response": safety_response,
        "route_source": "guide_sitewide_safety_boundary",
        "handoff": "safety", "handoff_mode": "interrupt",
        "safety": {"interrupt": True, "bypasses_llm": True, "bypasses_retrieval": True},
        "recommendation": {"title": "Must not appear", "url": "https://example.org/"},
    }
    fake_exact = {
        "expected_response": "This unrelated frozen answer must never replace an active safety intervention.",
        "doorway_title": "Unrelated", "doorway_url": "https://example.org/",
    }
    result, status = _run_outer_visitor_boundary(monkeypatch, payload, exact_standard=fake_exact)
    assert status == 200
    assert result["response"] == safety_response
    assert result["intent"] == "SAFETY_INTERRUPT"
    assert result["safety"]["interrupt"] is True
    assert result.get("recommendation") is None  # Safety finalization strips unrelated optional doorway.
    assert result["doorway_decision"] == "omit"
    assert result["gold_star_v2_quality_floor"]["status"] == "not_applicable"
    envelope = result["gold_star_v2_quality_floor"]["answer_envelope"]
    assert envelope["state"] == "safety_intervention"
    assert envelope["route"]["source"] == "guide_sitewide_safety_boundary"
    assert "guide_outer_visitor_response_boundary" in envelope["route"]["visitor_boundaries"]


def test_actual_outer_visitor_boundary_rejects_question_and_archive_prefaces(monkeypatch):
    query = "What is the difference between growth, adaptation, maturity, and integration?"
    payload = {
        "ok": True,
        "query": query,
        "intent": "TOPICAL_INQUIRY",
        "response": (
            "Your question asks: what is the difference between growth, adaptation, maturity, and integration? "
            "The Archive material available here offers this starting point: From Self-Development to the Care of What Endures."
        ),
        "recommendation": {
            "title": "Shadow Work & Integration",
            "url": "https://geralddaquila.com/shadow-work-integration/",
        },
        "route_source": "general_guide_composition",
        "response_provenance": {"class": "llm"},
    }

    result, status = _run_outer_visitor_boundary(monkeypatch, payload)

    assert status == 503
    assert result["ok"] is False
    assert result["error_type"] == "gold_star_v2_quality_floor_rejected"  # Shared answer floor rejects this preface first.
    assert "answer_basis" not in result  # Quality-floor rejection occurs before answer-integrity metadata is attached.
    assert "recommendation" not in result  # Quality-floor rejection occurs before optional doorway metadata.
    assert "canonical_doorway" not in result
    assert "doorway_decision" not in result  # Floor rejection is returned before terminal doorway disposition.
    assert result["response"] == ""  # Shared floor rejection returns its error payload without prose.


def test_actual_outer_visitor_boundary_preserves_authoritative_deterministic_comparative_floor(monkeypatch):
    query = "What is the difference between growth, adaptation, maturity, and integration?"
    payload = {
        "ok": True,
        "query": query,
        "intent": "TOPICAL_INQUIRY",
        "response": (
            "Growth expands a system's capacities; adaptation changes how it responds to conditions; "
            "maturity develops discernment and stability; integration brings its parts into coherent relationship. "
            "They are related but not interchangeable."
        ),
        "route_source": "general_guide_composition",
        "response_provenance": {"class": "llm"},
    }

    result, status = _run_outer_visitor_boundary(monkeypatch, payload)

    assert status == 200
    assert result["ok"] is True
    assert result["gold_star_v2_quality_floor"]["status"] == "pass"
    # The reviewed deterministic answer is the valid floor for this exact query.
    # Its Gold Star record is structural-learning authority, not exact-answer
    # authority; the unvalidated provider candidate cannot displace the floor.
    response = result["response"].casefold()
    for term in ("growth", "adaptation", "maturity", "integration"):
        assert term in response
    assert "not as a fixed four-step ladder" in response



def test_basic_inquiry_provider_exhaustion_context_is_always_bound():
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")
    start = source.index("def _basic_inquiry_response(")
    end = source.index("\ndef ", start + 5)
    function = source[start:end]
    query_binding = function.index('query = str(query or "").strip()')
    interpretation_binding = function.index("interpretation = (", query_binding)
    first_use = function.index("(interpretation or {}).get(")
    assert query_binding < interpretation_binding < first_use
    assert 'task_recovery.get("interpretation")' in function[interpretation_binding:first_use]


def test_provider_exhaustion_none_result_is_normalized_before_response_access():
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")
    start = source.index("recovery = _basic_inquiry_provider_exhaustion_response(")
    end = source.index("recovery_text = _sanitize_basic_inquiry_response(", start)
    recovery_setup = source[start:end]
    assert "recovery = recovery if isinstance(recovery, dict) else {}" in recovery_setup
    assert "recovery.get(" not in recovery_setup


def test_basic_inquiry_final_boundary_uses_archive_developmental_recovery_after_comparison_rejection():
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")
    start = source.index("def _basic_inquiry_response(")
    end = source.index("\ndef ", start + 5)
    function = source[start:end]

    assert "human_development_comparison_final_contract" in function
    assert "_comparison_semantic_failure" in function
    assert 'answer_basis = dict(_human_development_candidate["answer_basis"])' in function
    assert "_archive_developmental_comparison_document" in function
    assert "_evidence_documents.append(dict(_archive_developmental_comparison_document))" in function
    assert "_archive_developmental_comparison" in function

def test_public_api_asgi_path_applies_real_unseen_gold_star_fallback(monkeypatch):
    import json
    from fastapi.testclient import TestClient
    import main

    query = (
        "How should a group decide what to protect when one person's priorities mean "
        "another person will lose something deeply valued?"
    )

    # Keep the inner request adapter deterministic, but do not mock the lesson
    # selector, deterministic composer, finalizer, outer visitor boundary, or
    # response-floor contract.
    monkeypatch.setattr(main, "_resolve_exact_guide_gold_standard", lambda value: None)
    monkeypatch.setattr(main, "_apply_exact_gold_standard_authority_to_payload", lambda value: value)
    monkeypatch.setattr(main, "_apply_registered_personal_decision_agency_contract", lambda value, question: value)
    monkeypatch.setattr(main, "is_ai_workforce_restructuring_question", lambda value: False)
    monkeypatch.setattr(main, "_guide_enforce_terminal_doorway_policy", lambda value, question: value)
    monkeypatch.setattr(main, "_gold_star_doorway_omission_is_justified", lambda standard: False)

    async def deterministic_inner_request(scope, receive, send):
        raw = await main._use_request_body(receive)
        request_payload = json.loads(raw.decode("utf-8")) if raw else {}
        actual_query = str(request_payload.get("query") or "")
        recovery = main._basic_inquiry_round1_deterministic_response(
            actual_query, {}, {}
        )
        await main._use_send_json(send, {
            "ok": True,
            "query": actual_query,
            "intent": "TOPICAL_INQUIRY",
            "response": recovery["response"],
            "route_source": "guide_basic_inquiry_recovery",
            "response_provenance": {"class": "deterministic_recovery"},
        })

    monkeypatch.setattr(main, "_use_request_boundary", deterministic_inner_request)

    response = TestClient(main.app).post("/api/query", json={"query": query})

    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is True
    assert body["route_source"] == "guide_basic_inquiry_recovery"
    assert "competing interests and possible losses" in body["response"]
    assert "false consensus" in body["response"]
    assert "least power" in body["response"]
    assert body["gold_star_v2_quality_floor"]["status"] == "pass"
    assert body["gold_star_v2_quality_floor"]["answer_envelope"]["route"]["source"] == (
        "guide_basic_inquiry_recovery"
    )


def test_outer_boundary_emits_one_content_free_terminal_disposition(monkeypatch):
    import main

    query = "What is a bounded deterministic answer?"
    payload = {
        "ok": True,
        "query": query,
        "intent": "TOPICAL_INQUIRY",
        "response": "A bounded deterministic answer follows predefined rules.",
        "response_provenance": {"class": "deterministic_recovery"},
    }
    events = []
    monkeypatch.setattr(
        main, "_emit_guide_outcome",
        lambda event, **fields: events.append((event, fields)),
    )

    result, status = _run_outer_visitor_boundary(monkeypatch, payload)
    terminal = [fields for event, fields in events if event == "gold_star_request_terminal"]

    assert status == 200
    assert result["ok"] is True
    assert len(terminal) == 1
    assert terminal[0]["eligibility_disposition"] == "deterministic_answer_bypass"
    assert terminal[0]["gold_star_seam_reached"] is False
    assert terminal[0]["composition_attempt_count"] == 0
    assert not ({"query", "question", "answer", "response", "user_id", "session_id"} & set(terminal[0]))


def test_outer_boundary_terminal_disposition_uses_actual_adjudication_seam(monkeypatch):
    import asyncio
    import json
    import main

    monkeypatch.setattr(main, "_resolve_exact_guide_gold_standard", lambda query: None)
    monkeypatch.setattr(main, "_apply_exact_gold_standard_authority_to_payload", lambda value: value)
    monkeypatch.setattr(main, "_apply_registered_personal_decision_agency_contract", lambda value, query: value)
    monkeypatch.setattr(main, "is_ai_workforce_restructuring_question", lambda query: False)
    monkeypatch.setattr(main, "_guide_enforce_terminal_doorway_policy", lambda value, query: value)
    monkeypatch.setattr(main, "_gold_star_doorway_omission_is_justified", lambda standard: False)

    events = []
    monkeypatch.setattr(
        main, "_emit_guide_outcome",
        lambda event, **fields: events.append((event, fields)),
    )

    query = "How should a group make a fair decision?"
    payload = {
        "ok": True,
        "query": query,
        "intent": "TOPICAL_INQUIRY",
        "response": "A fair decision makes its reasons and burdens visible.",
        "response_provenance": {"class": "deterministic_recovery"},
    }

    async def fake_request_boundary(scope, receive, send):
        main._gold_star_ledger.begin_composition_attempt()
        main._gold_star_ledger.build_adjudication_trace({"candidates": []})
        await main._use_send_json(send, payload)

    monkeypatch.setattr(main, "_use_request_boundary", fake_request_boundary)
    request_body = json.dumps({"query": query}).encode("utf-8")
    received = False

    async def receive():
        nonlocal received
        if received:
            return {"type": "http.disconnect"}
        received = True
        return {"type": "http.request", "body": request_body, "more_body": False}

    sent = []

    async def send(message):
        sent.append(message)

    scope = {"type": "http", "method": "POST", "path": "/api/query"}
    asyncio.run(main._guide_outer_visitor_response_boundary(scope, receive, send))
    terminal = [fields for event, fields in events if event == "gold_star_request_terminal"]

    assert len(terminal) == 1
    assert terminal[0]["eligibility_disposition"] == "gold_star_seam_reached"
    assert terminal[0]["gold_star_seam_reached"] is True
    assert terminal[0]["composition_attempt_count"] == 1


def test_final_visitor_boundary_reasserts_frozen_exact_answers_after_terminal_contract(monkeypatch):
    import asyncio
    import json
    import main

    original_apply = main._apply_exact_gold_standard_authority_to_payload
    original_terminal_contract = main.general_guide_composition.apply_terminal_response_contract

    def terminal_contract_rewrite(query, payload):
        result = original_terminal_contract(query, payload)
        result["response"] = "A paraphrased answer that must not replace the frozen record."
        if "answer" in result:
            result["answer"] = result["response"]
        return result

    monkeypatch.setattr(
        main,
        "_apply_registered_personal_decision_agency_contract",
        lambda value, query: value,
    )
    monkeypatch.setattr(main, "is_ai_workforce_restructuring_question", lambda query: False)
    monkeypatch.setattr(main, "_guide_enforce_terminal_doorway_policy", lambda value, query: value)
    monkeypatch.setattr(main, "_gold_star_doorway_omission_is_justified", lambda standard: False)
    monkeypatch.setattr(main, "_apply_exact_gold_standard_authority_to_payload", original_apply)
    monkeypatch.setattr(
        main.general_guide_composition,
        "apply_terminal_response_contract",
        terminal_contract_rewrite,
    )

    for query in (
        "What is the Living Archive, and what is it not?",
        "How does the Archive distinguish tools from the purposes they serve?",
    ):
        standard = main._resolve_exact_guide_gold_standard(query)
        assert standard is not None
        assert standard["expected_response"]

        monkeypatch.setattr(
            main,
            "_resolve_exact_guide_gold_standard",
            lambda _query, selected=standard: selected,
        )

        async def fake_request_boundary(scope, receive, send):
            await main._use_send_json(send, {
                "ok": True,
                "query": query,
                "intent": "TOPICAL_INQUIRY",
                "response": "Provider-generated draft.",
            })

        monkeypatch.setattr(main, "_use_request_boundary", fake_request_boundary)
        request_body = json.dumps({"query": query}).encode("utf-8")
        received = False

        async def receive():
            nonlocal received
            if received:
                return {"type": "http.disconnect"}
            received = True
            return {"type": "http.request", "body": request_body, "more_body": False}

        sent = []

        async def send(message):
            sent.append(message)

        scope = {"type": "http", "method": "POST", "path": "/api/query"}
        asyncio.run(main._guide_outer_visitor_response_boundary(scope, receive, send))
        raw = next(item["body"] for item in sent if item["type"] == "http.response.body")
        status = next(item["status"] for item in sent if item["type"] == "http.response.start")
        result = json.loads(raw.decode("utf-8"))

        assert status == 200
        assert result["response"] == standard["expected_response"]
        if "answer" in result:
            assert result["answer"] == standard["expected_response"]


def test_outer_visitor_boundary_restores_immutable_exact_gold_star_after_provider_composition(monkeypatch):
    import main
    from general_guide_gold_standards import resolve_exact_gold_standard

    query = "How should a person act when they cannot model the whole system?"
    approved = resolve_exact_gold_standard(query)
    assert approved is not None
    expected = approved["expected_response"]
    provider_composed = "A provider-generated shorter answer that must not replace the approved Gold Star."
    payload = {
        "ok": True, "query": query, "intent": "TOPICAL_INQUIRY",
        "response": provider_composed, "answer": provider_composed,
        "route_source": "general_guide_composition",
        "response_provenance": {"class": "llm"},
    }

    result, status = _run_outer_visitor_boundary(monkeypatch, payload, exact_standard=approved)

    assert status == 200
    assert result["response"] == expected
    assert result["answer"] == expected
    assert result["response"] != provider_composed
    assert result["gold_star_v2_quality_floor"]["status"] == "pass"


def test_active_use_core_visitor_query_resolves_exact_gold_star_before_retrieval_or_llm():
    """Guard the WordPress-facing USE /api/query handler, not only main.py's Guide route."""
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "use_core.py").read_text(encoding="utf-8")
    start = source.index("async def handle_query(")
    end = source.index("\n@app.", start + 10)
    handler = source[start:end]
    resolver = handler.index("resolve_exact_gold_standard(query_str)")
    retrieval = handler.index("fetch_canonical_context(query_str)")
    model = handler.index("generate_llm_response(")
    exact_response = handler.index("exact_gold_standard.get(\"expected_response\")")
    progressive = handler.index("progressive_inquiry_invitation(progressive_state)")
    assert resolver < retrieval < model
    assert resolver < exact_response < model
    assert "if exact_gold_standard is not None:" in handler
    assert "if exact_gold_standard is None:" in handler
    assert progressive > resolver
    assert "if exact_gold_standard is None:" in handler[progressive - 360:progressive]


def test_public_api_asgi_path_returns_substantive_constitutional_resilience_recovery(monkeypatch):
    """Exercise the app's real outer visitor boundary for the screenshot query."""
    import json
    from fastapi.testclient import TestClient
    import main
    from deterministic_answer_recovery import compose_recovery

    query = "What does constitutional reasoning contribute to institutional resilience?"

    # Keep Gold Star authority inactive for this novel query. The actual main.app
    # and final response floor remain in place; only the inner route adapter is
    # replaced so provider/retrieval availability cannot obscure this regression.
    monkeypatch.setattr(main, "_resolve_exact_guide_gold_standard", lambda value: None)
    monkeypatch.setattr(main, "_apply_exact_gold_standard_authority_to_payload", lambda value: value)
    monkeypatch.setattr(main, "_apply_registered_personal_decision_agency_contract", lambda value, question: value)
    monkeypatch.setattr(main, "is_ai_workforce_restructuring_question", lambda value: False)
    monkeypatch.setattr(main, "_guide_enforce_terminal_doorway_policy", lambda value, question: value)
    monkeypatch.setattr(main, "_gold_star_doorway_omission_is_justified", lambda standard: False)

    async def deterministic_inner_request(scope, receive, send):
        raw = await main._use_request_body(receive)
        request_payload = json.loads(raw.decode("utf-8")) if raw else {}
        actual_query = str(request_payload.get("query") or "")
        answer = compose_recovery(actual_query)
        await main._use_send_json(send, {
            "ok": True,
            "query": actual_query,
            "intent": "TOPICAL_INQUIRY",
            "response": answer,
            "route_source": "guide_constitutional_resilience_recovery",
            "response_provenance": {"class": "deterministic_recovery"},
        })

    monkeypatch.setattr(main, "_use_request_boundary", deterministic_inner_request)
    response = TestClient(main.app).post("/api/query", json={"query": query})

    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is True
    assert body["route_source"] == "guide_constitutional_resilience_recovery"
    answer = body["response"].casefold()
    for mechanism in (
        "shared rules and principles",
        "resolve disputes and review decisions",
        "legitimate dissent",
        "accountable adaptation",
        "shocks or change",
    ):
        assert mechanism in answer
    assert "the question about" not in answer
    assert "a useful answer should distinguish" not in answer
    assert body["gold_star_v2_quality_floor"]["status"] == "pass"
    assert body["gold_star_v2_quality_floor"]["answer_envelope"]["route"]["source"] == (
        "guide_constitutional_resilience_recovery"
    )



def test_real_api_query_route_recovers_substantive_answer_after_basic_inquiry_failure(monkeypatch):
    """Run the real ASGI /api/query route; force a dependency failure, not a route substitute."""
    import main

    query = "What does constitutional reasoning contribute to institutional resilience?"

    # Exercise the production handler and its terminal recovery branch. Inject a
    # controlled failure at Basic Inquiry's callable seam; do not replace the
    # ASGI route, request boundary, response serializer, or final quality floor.
    def fail_basic_inquiry(*args, **kwargs):
        raise RuntimeError("controlled provider/retrieval failure")

    monkeypatch.setattr(main, "_basic_inquiry_response", fail_basic_inquiry)
    monkeypatch.setattr(main, "_fetch_terminal_recovery_context", lambda question: {})

    from fastapi.testclient import TestClient
    response = TestClient(main.app).post("/api/query", json={"query": query})

    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is True
    answer = str(body.get("response") or "").casefold()
    for mechanism in (
        "shared rules and principles",
        "resolve disputes and review decisions",
        "legitimate dissent",
        "accountable adaptation",
        "shocks or change",
    ):
        assert mechanism in answer
    assert "the question about" not in answer
    assert "a useful answer should distinguish" not in answer
    # Regression for the observed live failure: subject-specific recovery must
    # win before generic reflective-concept recovery, even after upstream failure.
    assert answer.startswith("constitutional reasoning contributes to institutional resilience by")
    assert "basic commitments, limits on authority, and decision procedures" in answer
    assert len([paragraph for paragraph in answer.split("\n\n") if paragraph.strip()]) == 3
    assert body["gold_star_v2_quality_floor"]["status"] == "pass"
    assert body["gold_star_v2_quality_floor"]["answer_envelope"]["route"]["source"] == (
        "guide_basic_inquiry_recovery"
    )



def test_basic_inquiry_deterministic_boundary_prioritizes_constitutional_resilience_contribution():
    import main

    query = "What does constitutional reasoning contribute to institutional resilience?"
    result = main._basic_inquiry_round1_deterministic_response(query, {}, {})
    answer = str(result.get("response") or "").casefold()

    assert answer.startswith(
        "constitutional reasoning contributes to institutional resilience by"
    )
    assert "basic commitments, limits on authority, and decision procedures" in answer
    assert "resolve disputes and review decisions" in answer
    assert "protects legitimate dissent" in answer
    assert "accountable adaptation" in answer
    assert "the question about" not in answer
    assert "a useful answer should distinguish" not in answer
    assert result["provider"] == "guide_constitutional_resilience_recovery"
    assert result["llm_invoked"] is False
