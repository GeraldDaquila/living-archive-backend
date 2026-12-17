from visitor_failure_recovery import compose_visitor_failure_recovery


def test_transformation_rebranding_question_gets_bounded_substantive_recovery():
    result = compose_visitor_failure_recovery(
        "When does transformation become mere rebranding?"
    )
    response = result["response"]
    assert "decision rights" in response
    assert "incentives" in response
    assert "durable" in response
    assert "not presented as a synthesis" not in response
    assert "related continuation, not evidence for this answer" not in response
    assert "services were unavailable" not in response
    assert "decision rights" in response
    assert "does not substantiate this general-knowledge answer" in result["basis_explanation"]


def test_unknown_question_gets_transparent_nonempty_recovery_not_fake_answer():
    result = compose_visitor_failure_recovery(
        "How should our town prepare for a changing climate?"
    )
    response = result["response"]
    assert response
    assert "couldn't complete the full answer" in response
    assert "don't want to invent" in response
    assert "not a substantive answer" in response
    assert "Living Archive" in result["basis_explanation"]


def test_recovery_preserves_question_context_without_echoing_or_mutating_it():
    question = "What makes institutional learning real?"
    result = compose_visitor_failure_recovery(question)
    assert question == "What makes institutional learning real?"
    assert "Your question is still intact" in result["response"]


def test_runtime_failure_branch_routes_through_shared_visitor_finalizer():
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "main.py").read_text(
        encoding="utf-8"
    )
    start = source.index("# Universal visitor failure containment:")
    end = source.index("explicit_formation_route =", start)
    branch = source[start:end]
    assert "compose_visitor_failure_recovery(query)" in branch
    assert "_guide_finalize_visitor_payload(_visitor_payload, query)" in branch
    assert "return await _use_send_json(send, _visitor_payload, 200)" in branch
    assert branch.index("_guide_finalize_visitor_payload") < branch.index(
        "_use_send_json(send, _visitor_payload, 200)"
    )


def test_runtime_failure_branch_keeps_original_question_and_no_fabricated_destination():
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "main.py").read_text(
        encoding="utf-8"
    )
    start = source.index("# Universal visitor failure containment:")
    end = source.index("explicit_formation_route =", start)
    branch = source[start:end]
    assert '"query": query' in branch
    assert '"recommendation": None' in branch
    assert '"canonical_doorway": None' in branch



def test_transformation_rebranding_selects_the_reviewed_learning_and_correctability_doorway(monkeypatch):
    import main

    query = "When does “transformation” become mere rebranding?"
    assert main._select_verified_doorway_conceptual_family(query) == "transformation_rebranding"

    payload = {
        "ok": True,
        "query": query,
        "intent": "TOPICAL_INQUIRY",
        # Deliberately inject the legacy visitor-facing outage paragraph:
        # the outer finalizer must repair already-composed recovery payloads too.
        "response": (
            compose_visitor_failure_recovery(query)["response"]
            + "\n\nThis is a bounded general-knowledge orientation because the Guide's "
            "live answer and canonical-retrieval services were unavailable on this attempt. "
            "It is not presented as a synthesis of verified Living Archive sources. "
            "Any separately selected Archive resource is a related continuation, not evidence for this answer."
        ),
        "recommendation": None,
        "canonical_doorway": None,
        "answer_basis": {
            "kind": "general_knowledge",
            "label": "Bounded recovery orientation",
            "explanation": compose_visitor_failure_recovery(query)["basis_explanation"],
        },
        "response_provenance": {
            "class": "visitor_failure_recovery",
            "provider": "provider_independent_visitor_recovery",
            "model": None,
            "quality_adjusted_llm_eligible": False,
            "llm_invoked": False,
        },
        "processing": "visitor_failure_containment",
        "route_source": "guide_basic_inquiry_recovery",
    }

    terminal_calls = []
    original_terminal_policy = main._guide_enforce_terminal_doorway_policy

    def observe_terminal_policy(candidate, candidate_query):
        terminal_calls.append(candidate_query)
        return original_terminal_policy(candidate, candidate_query)

    monkeypatch.setattr(main, "_guide_enforce_terminal_doorway_policy", observe_terminal_policy)
    finalized = main._guide_finalize_visitor_payload(payload, query)

    assert terminal_calls == [query]
    doorway = finalized["recommendation"]
    assert doorway["title"] == "When Experience Can Change Us: The Two Capacities of a Living System"
    assert doorway["url"] == "https://geralddaquila.com/when-experience-can-change-us-the-two-capacities-of-a-living-system/"
    assert "experience" in doorway["rationale"].casefold()
    assert "change how the system acts" in doorway["rationale"].casefold()
    assert finalized["canonical_doorway"] == doorway
    assert finalized["doorway_title"] == doorway["title"]
    assert finalized["doorway_url"] == doorway["url"]
    assert finalized["response_provenance"]["class"] == "visitor_failure_recovery"
    assert "not presented as a synthesis of verified Living Archive sources" not in finalized["response"]
    assert "related continuation, not evidence for this answer" not in finalized["response"]
    assert "services were unavailable" not in finalized["response"]
    assert "related continuation, not the evidence source" not in doorway["rationale"]
    assert "change how the system acts" in doorway["rationale"]


def test_transformation_rebranding_doorway_respects_explicit_no_handoff():
    import main

    query = "When does transformation become mere rebranding? No links or resources, please."
    payload = {
        "ok": True,
        "query": query,
        "intent": "TOPICAL_INQUIRY",
        "response": compose_visitor_failure_recovery(query)["response"],
        "recommendation": None,
        "canonical_doorway": None,
        "answer_basis": {"kind": "general_knowledge", "label": "Bounded recovery orientation"},
        "response_provenance": {"class": "visitor_failure_recovery"},
        "processing": "visitor_failure_containment",
    }
    finalized = main._guide_finalize_visitor_payload(payload, query)
    assert finalized["recommendation"] is None
    assert finalized["canonical_doorway"] is None
    assert finalized["doorway_decision"] == "omit"


def test_transformation_rebranding_selector_does_not_capture_personal_or_brand_refresh_questions():
    import main

    assert main._select_verified_doorway_conceptual_family(
        "When does personal transformation become mere rebranding?"
    ) != "transformation_rebranding"
    assert main._select_verified_doorway_conceptual_family(
        "How should I rebrand a small business?"
    ) != "transformation_rebranding"


def test_readiness_question_gets_substantive_provider_independent_failure_recovery():
    question = "How can a person act wisely before they feel fully ready?"
    result = compose_visitor_failure_recovery(question)
    response = result["response"].casefold()

    assert "confidence is a feeling" in response
    assert "competence" in response
    assert "authority" in response
    assert "consent" in response
    assert "smallest responsible step" in response
    assert "remain accountable" in response
    assert "not a substantive answer" not in response
    assert "no Living Archive source attribution is claimed" in result["basis_explanation"]
    assert "no cross-question runtime authority" not in result["basis_explanation"]
    assert "cross-question runtime authority" in result["basis_explanation"]


def test_readiness_failure_recovery_survives_the_shared_visitor_finalizer():
    import main

    question = "How can a person act wisely before they feel fully ready?"
    recovery = compose_visitor_failure_recovery(question)
    payload = {
        "ok": True,
        "query": question,
        "intent": "TOPICAL_INQUIRY",
        "response": recovery["response"],
        "recommendation": None,
        "canonical_doorway": None,
        "answer_basis": {
            "kind": "general_knowledge",
            "label": "Bounded recovery orientation",
            "explanation": recovery["basis_explanation"],
        },
        "response_provenance": {
            "class": "visitor_failure_recovery",
            "provider": "provider_independent_visitor_recovery",
            "model": None,
            "quality_adjusted_llm_eligible": False,
            "llm_invoked": False,
        },
        "processing": "visitor_failure_containment",
    }
    finalized = main._guide_finalize_visitor_payload(payload, question)

    assert finalized["response"].strip()
    assert "confidence is a feeling" in finalized["response"].casefold()
    assert finalized["response_provenance"]["class"] == "visitor_failure_recovery"
    # Recovery answer survival does not authorize an unverified doorway. The
    # shared selector may select a fully verified destination or fail closed;
    # both public aliases must remain coherent either way.
    assert finalized["canonical_doorway"] == finalized["recommendation"]
    assert finalized["doorway_decision"] in {"selected", "omit"}
    if finalized["recommendation"] is not None:
        # An owner-approved exact Gold Star doorway has its own authority status;
        # ordinary recovered recommendations still require verified relevance.
        assert finalized["doorway_selection_status"] in {
            "VERIFIED_RELEVANT_DESTINATION",
            "APPROVED_EXACT_GOLD_STANDARD",
        }
        assert finalized["recommendation"]["url"].startswith("https://")
        assert finalized["recommendation"]["rationale"]
    else:
        assert finalized["doorway_selection_status"] in {
            "NO_RELEVANT_DESTINATION_AFTER_BOUNDED_SEARCH",
            "RETRIEVAL_OR_VERIFICATION_FAILURE",
            "NOT_EVALUATED",
            "APPROVED_EXACT_GOLD_STANDARD_NO_DOORWAY",
        }



def test_exact_gold_star_fast_path_emits_matching_response_and_answer_aliases(monkeypatch):
    import asyncio
    import json
    import main

    query = "What does it mean to become more capable of responsibility?"
    standard = main._final_exact_gold_standard_authority(query)
    assert standard is not None
    monkeypatch.setattr(main, "_gold_star_attach_route_context", lambda payload, *_args: payload)
    monkeypatch.setattr(main, "_sanitize_visitor_trace_payload", lambda payload: payload)

    sent = []

    async def send(message):
        sent.append(message)

    payload = {
        "ok": True,
        "query": query,
        "response": "stale or transformed response",
        "answer": "stale alias",
    }
    asyncio.run(main._use_send_exact_gold_star_json(send, payload, standard))

    body = next(message["body"] for message in sent if message["type"] == "http.response.body")
    delivered = json.loads(body)
    assert delivered["response"] == standard["expected_response"]
    assert delivered["answer"] == standard["expected_response"]
    assert delivered["answer"] == delivered["response"]


def test_exact_gold_star_is_served_before_retrieval_and_composition(monkeypatch):
    import asyncio
    import json
    import main

    query = "What does it mean to become more capable of responsibility?"
    standard = main._final_exact_gold_standard_authority(query)
    assert standard is not None
    assert standard["gold_star_capabilities"]["exact_answer_authority"] is True

    monkeypatch.setattr(main, "classify_safety", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(main, "verify_safety_session", lambda _token: None)
    monkeypatch.setattr(main._base, "_inquiry_profile", lambda _query: {"risk": False})
    monkeypatch.setattr(main, "_should_honor_protected_risk_profile", lambda *_args: False)
    monkeypatch.setattr(main, "_hypothetical_safety_calibration_payload", lambda _query: None)

    async def forbidden_inner_boundary(*_args, **_kwargs):
        raise AssertionError("exact Gold Star request entered retrieval/composition boundary")

    monkeypatch.setattr(main, "_use_request_boundary", forbidden_inner_boundary)
    delivered = {}

    async def capture_sender(send, payload, exact_standard):
        delivered["payload"] = dict(payload)
        delivered["standard"] = exact_standard
        delivered["status"] = 200
        body = json.dumps(payload).encode("utf-8")
        await send({"type": "http.response.start", "status": 200, "headers": [(b"content-type", b"application/json")]})
        await send({"type": "http.response.body", "body": body, "more_body": False})

    monkeypatch.setattr(main, "_use_send_exact_gold_star_json", capture_sender)
    raw = json.dumps({"query": query, "history": []}).encode("utf-8")
    received = False

    async def receive():
        nonlocal received
        if not received:
            received = True
            return {"type": "http.request", "body": raw, "more_body": False}
        return {"type": "http.disconnect"}

    sent = []

    async def send(message):
        sent.append(message)

    asyncio.run(main._guide_outer_visitor_response_boundary(
        {"type": "http", "method": "POST", "path": "/api/query", "headers": []},
        receive,
        send,
    ))

    assert delivered["status"] == 200
    assert delivered["payload"]["response"] == standard["expected_response"]
    assert delivered["payload"]["processing"] == "final_visitor_boundary_exact_gold_standard"
    assert delivered["payload"]["response_provenance"]["llm_invoked"] is False
    assert sent[-1]["type"] == "http.response.body"
