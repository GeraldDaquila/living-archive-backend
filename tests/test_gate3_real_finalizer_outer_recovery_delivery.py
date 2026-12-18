"""Real finalizer + outer ASGI delivery regression for provider-free visitor recovery.

Synthetic recovery is injected at the inner request seam. The shared visitor
finalizer and outer serialization/terminal telemetry boundary remain real.
No provider, retrieval, Render, or production requests are made.
"""
import asyncio
import json
import re

import main
from visitor_failure_recovery import compose_visitor_failure_recovery


async def _deliver_recovery(query):
    sent = []
    events = []
    recovery = compose_visitor_failure_recovery(query)
    candidate = {
        "ok": True,
        "query": query,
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
        "route_source": "guide_basic_inquiry_recovery",
    }

    async def inner(scope, receive, send):
        body = json.dumps(candidate).encode("utf-8")
        await send({
            "type": "http.response.start",
            "status": 200,
            "headers": [(b"content-type", b"application/json"),
                        (b"content-length", str(len(body)).encode())],
        })
        await send({"type": "http.response.body", "body": body, "more_body": False})

    async def receive():
        body = json.dumps({"query": query}).encode("utf-8")
        return {"type": "http.request", "body": body, "more_body": False}

    async def send(message):
        sent.append(message)

    original_inner = main._use_request_boundary
    original_emit = main._emit_guide_outcome
    main._use_request_boundary = inner
    main._emit_guide_outcome = lambda event, **fields: events.append((event, fields))
    try:
        await main._guide_outer_visitor_response_boundary(
            {"type": "http", "method": "POST", "path": "/api/query",
             "headers": [(b"content-type", b"application/json")]},
            receive, send,
        )
    finally:
        main._use_request_boundary = original_inner
        main._emit_guide_outcome = original_emit

    start = next(item for item in sent if item.get("type") == "http.response.start")
    body = b"".join(
        item.get("body", b"") for item in sent
        if item.get("type") == "http.response.body"
    )
    return start["status"], json.loads(body), events


def test_provider_free_recovery_basis_provenance_and_terminal_event_survive_real_delivery():
    query = "When does transformation become mere rebranding?"
    status, delivered, events = asyncio.run(_deliver_recovery(query))

    assert status == 200
    assert delivered["ok"] is True
    assert delivered["query"] == query
    correlation_id = delivered["request_correlation_id"]
    assert re.fullmatch(r"[0-9a-f]{32}", correlation_id or "")
    assert delivered["response"]
    assert delivered.get("canonical_doorway") == delivered.get("recommendation")
    assert delivered["answer_basis"]["kind"] == "general_knowledge"
    assert delivered["answer_basis"]["explanation"]
    assert delivered["response_provenance"]["class"] == "visitor_failure_recovery"
    assert delivered["response_provenance"]["provider"] == "provider_independent_visitor_recovery"
    assert delivered["response_provenance"]["llm_invoked"] is False
    explanation = delivered["answer_basis"]["explanation"]
    assert "does not substantiate this general-knowledge answer" in explanation
    assert "no Living Archive source attribution is claimed" in explanation
    assert "destination does not substantiate" in explanation

    terminal = [
        fields for event, fields in events
        if event == "gold_star_request_terminal"
    ]
    assert len(terminal) == 1
    assert terminal[0]["request_id"] == correlation_id
    assert terminal[0]["eligibility_disposition"] == "visitor_failure_recovery"
    assert terminal[0]["terminal_state"] == "no_composition_attempt"

    serialized_telemetry = json.dumps(events).casefold()
    assert query.casefold() not in serialized_telemetry
    assert delivered["response"].casefold() not in serialized_telemetry
    assert "response_excerpt" not in serialized_telemetry



def test_generic_service_limited_recovery_survives_real_delivery_without_claiming_answer_or_archive_search():
    query = "How should our town prepare for a changing climate?"
    status, delivered, events = asyncio.run(_deliver_recovery(query))

    assert status == 200
    assert delivered["ok"] is True
    assert delivered["query"] == query
    assert delivered["response"]
    assert "not a substantive answer" in delivered["response"]
    assert "couldn't complete the full answer" in delivered["response"]
    assert delivered["answer_basis"]["kind"] == "general_knowledge"
    assert "no substantive answer" in delivered["answer_basis"]["explanation"]
    assert "no substantive answer or Living Archive attribution is claimed" in delivered["answer_basis"]["explanation"]
    assert delivered["response_provenance"]["class"] == "visitor_failure_recovery"
    assert delivered["response_provenance"]["llm_invoked"] is False

    correlation_id = delivered["request_correlation_id"]
    assert re.fullmatch(r"[0-9a-f]{32}", correlation_id or "")
    terminal = [
        fields for event, fields in events
        if event == "gold_star_request_terminal"
    ]
    assert len(terminal) == 1
    assert terminal[0]["request_id"] == correlation_id
    assert terminal[0]["eligibility_disposition"] == "visitor_failure_recovery"
    serialized_telemetry = json.dumps(events).casefold()
    assert query.casefold() not in serialized_telemetry
    assert delivered["response"].casefold() not in serialized_telemetry



def test_bounded_foundation_recovery_survives_real_delivery_with_explicit_scope():
    query = "What is the Living Archive?"
    recovery = main._basic_inquiry_provider_exhaustion_response(
        query, {}, {}, recommendation_available=False
    )
    assert recovery["provider"] == "bounded_foundation_provider_exhaustion_recovery"
    candidate = {
        "ok": True,
        "query": query,
        "intent": "TOPICAL_INQUIRY",
        "response": recovery["response"],
        "recommendation": recovery.get("recommendation"),
        "canonical_doorway": recovery.get("canonical_doorway"),
        "answer_basis": {
            "kind": "general_knowledge",
            "label": "Bounded foundation recovery",
            "explanation": "A deterministic foundation recovery answer; no provider execution is claimed.",
        },
        "response_provenance": {
            "class": "deterministic_recovery",
            "provider": recovery["provider"],
            "model": None,
            "quality_adjusted_llm_eligible": False,
            "llm_invoked": False,
        },
        "processing": "provider_exhaustion_recovery",
        "route_source": "guide_basic_inquiry_recovery",
    }

    async def inner(scope, receive, send):
        body = json.dumps(candidate).encode("utf-8")
        await send({
            "type": "http.response.start",
            "status": 200,
            "headers": [(b"content-type", b"application/json"),
                        (b"content-length", str(len(body)).encode())],
        })
        await send({"type": "http.response.body", "body": body, "more_body": False})

    sent, events = [], []
    async def receive():
        return {"type": "http.request", "body": json.dumps({"query": query}).encode(),
                "more_body": False}
    async def send(message):
        sent.append(message)

    original_inner, original_emit = main._use_request_boundary, main._emit_guide_outcome
    main._use_request_boundary = inner
    main._emit_guide_outcome = lambda event, **fields: events.append((event, fields))
    try:
        awaitable = main._guide_outer_visitor_response_boundary(
            {"type": "http", "method": "POST", "path": "/api/query",
             "headers": [(b"content-type", b"application/json")]},
            receive, send,
        )
        asyncio.run(awaitable)
    finally:
        main._use_request_boundary, main._emit_guide_outcome = original_inner, original_emit

    start = next(item for item in sent if item.get("type") == "http.response.start")
    body = b"".join(item.get("body", b"") for item in sent
                    if item.get("type") == "http.response.body")
    delivered = json.loads(body)
    assert start["status"] == 200
    assert delivered["response"] == recovery["response"]
    assert "connected body of essays" in delivered["response"]
    assert "finding your bearings" in delivered["response"]
    assert delivered["response_provenance"]["provider"] == "bounded_foundation_provider_exhaustion_recovery"
    assert delivered["response_provenance"]["llm_invoked"] is False
    assert delivered["answer_basis"]["kind"] == "general_knowledge"
    correlation_id = delivered["request_correlation_id"]
    assert re.fullmatch(r"[0-9a-f]{32}", correlation_id or "")
    terminal = [fields for event, fields in events if event == "gold_star_request_terminal"]
    assert len(terminal) == 1
    assert terminal[0]["request_id"] == correlation_id
    assert terminal[0]["eligibility_disposition"] == "deterministic_answer_bypass"
    telemetry = json.dumps(events).casefold()
    assert query.casefold() not in telemetry
    assert recovery["response"].casefold() not in telemetry



def test_bounded_social_mechanism_recovery_survives_real_finalizer_and_outer_delivery():
    query = "How do myths, symbols, and stories organize collective life?"
    recovery = main._basic_inquiry_provider_exhaustion_response(
        query, {}, {}, recommendation_available=True
    )
    assert recovery["provider"] == "bounded_social_mechanism_provider_exhaustion_recovery"
    assert "coastal village" in recovery["response"]
    assert "shared watch rota" in recovery["response"]

    candidate = {
        "ok": True,
        "query": query,
        "intent": "TOPICAL_INQUIRY",
        "response": recovery["response"],
        "recommendation": recovery.get("recommendation"),
        "canonical_doorway": recovery.get("canonical_doorway"),
        "answer_basis": {
            "kind": "general_knowledge",
            "label": "Bounded social mechanism recovery",
            "explanation": "A deterministic mechanism-first recovery; no Archive source retrieval is claimed.",
        },
        "response_provenance": {
            "class": "deterministic_recovery",
            "provider": recovery["provider"],
            "model": None,
            "quality_adjusted_llm_eligible": False,
            "llm_invoked": False,
        },
        "processing": "provider_exhaustion_recovery",
        "route_source": "guide_basic_inquiry_recovery",
    }

    async def inner(scope, receive, send):
        body = json.dumps(candidate).encode("utf-8")
        await send({
            "type": "http.response.start",
            "status": 200,
            "headers": [(b"content-type", b"application/json"),
                        (b"content-length", str(len(body)).encode())],
        })
        await send({"type": "http.response.body", "body": body, "more_body": False})

    sent, events = [], []
    async def receive():
        return {"type": "http.request", "body": json.dumps({"query": query}).encode(),
                "more_body": False}
    async def send(message):
        sent.append(message)

    original_inner, original_emit = main._use_request_boundary, main._emit_guide_outcome
    main._use_request_boundary = inner
    main._emit_guide_outcome = lambda event, **fields: events.append((event, fields))
    try:
        awaitable = main._guide_outer_visitor_response_boundary(
            {"type": "http", "method": "POST", "path": "/api/query",
             "headers": [(b"content-type", b"application/json")]},
            receive, send,
        )
        asyncio.run(awaitable)
    finally:
        main._use_request_boundary, main._emit_guide_outcome = original_inner, original_emit

    start = next(item for item in sent if item.get("type") == "http.response.start")
    body = b"".join(item.get("body", b"") for item in sent
                    if item.get("type") == "http.response.body")
    delivered = json.loads(body)
    assert start["status"] == 200
    assert delivered["response"] == recovery["response"]
    assert "coastal village" in delivered["response"]
    assert "shared watch rota" in delivered["response"]
    assert delivered["response_provenance"]["provider"] == recovery["provider"]
    assert delivered["response_provenance"]["llm_invoked"] is False
    assert delivered["answer_basis"]["kind"] == "general_knowledge"
    assert delivered["answer_basis"]["explanation"]

    correlation_id = delivered["request_correlation_id"]
    assert re.fullmatch(r"[0-9a-f]{32}", correlation_id or "")
    terminal = [fields for event, fields in events if event == "gold_star_request_terminal"]
    assert len(terminal) == 1
    assert terminal[0]["request_id"] == correlation_id
    assert terminal[0]["eligibility_disposition"] == "deterministic_answer_bypass"
    telemetry = json.dumps(events).casefold()
    assert query.casefold() not in telemetry
    assert recovery["response"].casefold() not in telemetry


def test_archive_passage_contrast_topic_clarification_survives_real_finalizer_outer_delivery():
    query = "Find two Archive passages that differ in emphasis and represent them fairly."
    import general_guide_composition as composition

    recovery = composition.archive_passage_contrast_recovery_from_context(
        query, main.use_core, {}
    )
    assert recovery is not None
    assert recovery["provider"] == "bounded_archive_passage_contrast_recovery"
    assert recovery["model"] == "deterministic-evidence-boundary"
    assert "I could not verify two distinct, substantive Archive passages" in recovery["response"]
    assert "if the Archive does not contain two qualifying passages, I will say so" in recovery["response"]

    candidate = {
        "ok": True,
        "query": query,
        "intent": "TOPICAL_INQUIRY",
        "response": recovery["response"],
        "recommendation": {
            "title": recovery.get("doorway_title", ""),
            "url": recovery.get("doorway_url", ""),
            "rationale": recovery.get("doorway_rationale", ""),
        },
        "canonical_doorway": {
            "title": recovery["doorway_title"],
            "url": recovery["doorway_url"],
            "rationale": recovery.get("doorway_rationale", ""),
        },
        "answer_basis": {
            "kind": "general_knowledge",
            "label": "Bounded source-comparison method",
            "explanation": "Methodological clarification only; no two source passages have yet been retrieved or attributed.",
        },
        "response_provenance": {
            "class": "deterministic_recovery",
            "provider": recovery["provider"],
            "model": recovery["model"],
            "quality_adjusted_llm_eligible": False,
            "llm_invoked": False,
        },
        "processing": recovery["processing"],
        "route_source": recovery["route_source"],
    }

    async def inner(scope, receive, send):
        body = json.dumps(candidate).encode("utf-8")
        await send({
            "type": "http.response.start",
            "status": 200,
            "headers": [(b"content-type", b"application/json"),
                        (b"content-length", str(len(body)).encode())],
        })
        await send({"type": "http.response.body", "body": body, "more_body": False})

    sent, events = [], []
    async def receive():
        return {"type": "http.request", "body": json.dumps({"query": query}).encode(),
                "more_body": False}
    async def send(message):
        sent.append(message)

    original_inner, original_emit = main._use_request_boundary, main._emit_guide_outcome
    main._use_request_boundary = inner
    main._emit_guide_outcome = lambda event, **fields: events.append((event, fields))
    try:
        asyncio.run(main._guide_outer_visitor_response_boundary(
            {"type": "http", "method": "POST", "path": "/api/query",
             "headers": [(b"content-type", b"application/json")]},
            receive, send,
        ))
    finally:
        main._use_request_boundary, main._emit_guide_outcome = original_inner, original_emit

    start = next(item for item in sent if item.get("type") == "http.response.start")
    body = b"".join(item.get("body", b"") for item in sent
                    if item.get("type") == "http.response.body")
    delivered = json.loads(body)
    assert start["status"] == 200
    assert delivered["response"] == recovery["response"]
    assert "I could not verify two distinct, substantive Archive passages" in delivered["response"]
    assert "I will not invent a pair or claim that the Archive contains a disagreement" in delivered["response"]
    assert delivered["response_provenance"]["provider"] == recovery["provider"]
    assert delivered["response_provenance"]["llm_invoked"] is False
    assert delivered["answer_basis"]["kind"] == "general_knowledge"

    correlation_id = delivered["request_correlation_id"]
    assert re.fullmatch(r"[0-9a-f]{32}", correlation_id or "")
    terminal = [fields for event, fields in events if event == "gold_star_request_terminal"]
    assert len(terminal) == 1
    assert terminal[0]["request_id"] == correlation_id
    assert terminal[0]["eligibility_disposition"] == "deterministic_answer_bypass"
    telemetry = json.dumps(events).casefold()
    assert query.casefold() not in telemetry
    assert recovery["response"].casefold() not in telemetry




def test_archive_passage_contrast_recovery_bypasses_generic_terminal_rewrite():
    import general_guide_composition as composition

    query = "Find two Archive passages that differ in emphasis and represent them fairly."
    recovery = composition.archive_passage_contrast_recovery_from_context(
        query, main.use_core, {}
    )
    assert recovery is not None
    payload = {
        "ok": True,
        "query": query,
        "intent": "TOPICAL_INQUIRY",
        "response": recovery["response"],
        "response_provenance": {
            "class": "deterministic_recovery",
            "provider": recovery["provider"],
            "model": recovery["model"],
        },
        "recommendation": None,
        "canonical_doorway": None,
    }
    delivered = composition.apply_terminal_response_contract(query, payload)
    assert delivered["response"] == recovery["response"]


def test_archive_passage_contrast_preserver_accepts_only_exact_provider_free_envelope():
    import general_guide_composition as composition

    query = "Find two Archive passages that differ in emphasis and represent them fairly."
    recovery = composition.archive_passage_contrast_recovery_from_context(
        query, main.use_core, {}
    )
    assert recovery is not None
    nested = {
        "response": recovery["response"],
        "response_provenance": {
            "class": "deterministic_recovery",
            "provider": recovery["provider"],
            "model": recovery["model"],
        },
        "recommendation": None,
        "canonical_doorway": None,
    }
    assert composition.is_preserved_archive_passage_contrast_recovery(nested) is True

    altered_text = dict(nested)
    altered_text["response"] += " Unsupported claim."
    assert composition.is_preserved_archive_passage_contrast_recovery(altered_text) is False

    altered_producer = dict(nested)
    altered_producer["response_provenance"] = dict(nested["response_provenance"])
    altered_producer["response_provenance"]["provider"] = "untrusted-provider"
    assert composition.is_preserved_archive_passage_contrast_recovery(altered_producer) is False

    altered_model = dict(nested)
    altered_model["response_provenance"] = dict(nested["response_provenance"])
    altered_model["response_provenance"]["model"] = "llm-generated"
    assert composition.is_preserved_archive_passage_contrast_recovery(altered_model) is False

def test_non_substantive_social_recovery_is_rejected_at_real_outer_delivery_floor():
    query = "How do myths, symbols, and stories organize collective life?"
    weak = "Stories influence communities. Symbols shape behavior. Shared myths matter."
    candidate = {
        "ok": True,
        "query": query,
        "intent": "TOPICAL_INQUIRY",
        "response": weak,
        "recommendation": None,
        "canonical_doorway": None,
        "answer_basis": {
            "kind": "general_knowledge",
            "label": "Unsubstantiated candidate",
            "explanation": "Synthetic weak candidate used to verify terminal quality rejection.",
        },
        "response_provenance": {
            "class": "deterministic_recovery",
            "provider": "synthetic_quality_floor_rejection",
            "model": None,
            "quality_adjusted_llm_eligible": False,
            "llm_invoked": False,
        },
        "processing": "provider_exhaustion_recovery",
        "route_source": "guide_basic_inquiry_recovery",
    }

    async def inner(scope, receive, send):
        body = json.dumps(candidate).encode("utf-8")
        await send({
            "type": "http.response.start",
            "status": 200,
            "headers": [(b"content-type", b"application/json"),
                        (b"content-length", str(len(body)).encode())],
        })
        await send({"type": "http.response.body", "body": body, "more_body": False})

    sent, events = [], []
    async def receive():
        return {"type": "http.request", "body": json.dumps({"query": query}).encode(),
                "more_body": False}
    async def send(message):
        sent.append(message)

    original_inner, original_emit = main._use_request_boundary, main._emit_guide_outcome
    main._use_request_boundary = inner
    main._emit_guide_outcome = lambda event, **fields: events.append((event, fields))
    try:
        asyncio.run(main._guide_outer_visitor_response_boundary(
            {"type": "http", "method": "POST", "path": "/api/query",
             "headers": [(b"content-type", b"application/json")]},
            receive, send,
        ))
    finally:
        main._use_request_boundary, main._emit_guide_outcome = original_inner, original_emit

    start = next(item for item in sent if item.get("type") == "http.response.start")
    body = b"".join(item.get("body", b"") for item in sent
                    if item.get("type") == "http.response.body")
    delivered = json.loads(body)
    assert start["status"] == 503
    assert delivered["ok"] is False
    assert delivered["error_type"] == "gold_star_v2_quality_floor_rejected"
    assert delivered["gold_star_v2_quality_floor"]["reason"] == "social_mechanism_example_not_demonstrated"
    correlation_id = delivered["request_correlation_id"]
    assert re.fullmatch(r"[0-9a-f]{32}", correlation_id or "")
    terminal = [fields for event, fields in events if event == "gold_star_request_terminal"]
    assert len(terminal) == 1
    assert terminal[0]["request_id"] == correlation_id
    telemetry = json.dumps(events).casefold()
    assert query.casefold() not in telemetry
    assert weak.casefold() not in telemetry


def test_actual_basic_inquiry_handler_exception_reaches_independent_visitor_recovery(monkeypatch):
    """Drive the real handler catch, real recovery composer, and real outer finalizer."""
    import visitor_failure_recovery

    query = "Explain how shared stories and symbols can coordinate collective action."
    recovery_calls = []
    events = []
    sent = []
    real_recovery = visitor_failure_recovery.compose_visitor_failure_recovery

    def fail_basic_inquiry(*args, **kwargs):
        raise TimeoutError("controlled provider/retrieval exhaustion")

    def observe_real_recovery(actual_query):
        recovery_calls.append(actual_query)
        return real_recovery(actual_query)

    monkeypatch.setattr(main, "_basic_inquiry_response", fail_basic_inquiry)
    monkeypatch.setattr(main, "_fetch_terminal_recovery_context", lambda query: {})
    monkeypatch.setattr(
        main, "_basic_inquiry_provider_exhaustion_response",
        lambda *args, **kwargs: {},
    )
    # Wrap, rather than replace, the real provider-independent composer. This
    # proves its actual response and basis survive the real request handler and
    # visitor finalizer instead of merely proving a fixture can be serialized.
    monkeypatch.setattr(
        visitor_failure_recovery, "compose_visitor_failure_recovery",
        observe_real_recovery,
    )
    monkeypatch.setattr(
        main, "_emit_guide_outcome",
        lambda event, **fields: events.append((event, fields)),
    )

    async def receive():
        return {
            "type": "http.request",
            "body": json.dumps({"query": query}).encode("utf-8"),
            "more_body": False,
        }

    async def send(message):
        sent.append(message)

    asyncio.run(main._guide_outer_visitor_response_boundary(
        {
            "type": "http",
            "method": "POST",
            "path": "/api/query",
            "headers": [(b"content-type", b"application/json")],
        },
        receive,
        send,
    ))

    start = next(item for item in sent if item.get("type") == "http.response.start")
    body = b"".join(
        item.get("body", b"") for item in sent
        if item.get("type") == "http.response.body"
    )
    delivered = json.loads(body)
    expected = real_recovery(query)

    assert recovery_calls == [query]
    assert start["status"] == 200
    assert delivered["ok"] is True
    assert delivered["query"] == query
    assert delivered["response"]
    assert delivered["response"] == expected["response"]
    assert "not a substantive answer" in delivered["response"]
    assert delivered["answer_basis"]["kind"] == "general_knowledge"
    assert delivered["answer_basis"]["explanation"] == expected["basis_explanation"]
    assert "no substantive answer or Living Archive attribution is claimed" in (
        delivered["answer_basis"]["explanation"]
    )
    provenance = delivered["response_provenance"]
    assert provenance["class"] == "visitor_failure_recovery"
    assert provenance["provider"] == "provider_independent_visitor_recovery"
    assert provenance["model"] is None
    assert provenance["quality_adjusted_llm_eligible"] is False
    assert provenance["llm_invoked"] is False
    correlation_id = delivered["request_correlation_id"]
    assert re.fullmatch(r"[0-9a-f]{32}", correlation_id or "")
    terminal = [
        fields for event, fields in events
        if event == "gold_star_request_terminal"
    ]
    assert len(terminal) == 1
    assert terminal[0]["request_id"] == correlation_id
    assert terminal[0]["eligibility_disposition"] == "visitor_failure_recovery"
    telemetry = json.dumps(events).casefold()
    assert query.casefold() not in telemetry
    assert delivered["response"].casefold() not in telemetry
    assert "response_excerpt" not in telemetry


def test_empty_real_recovery_helper_fails_closed_at_outer_asgi_delivery(monkeypatch):
    """An empty recovery result must not become a success-shaped visitor answer."""
    import visitor_failure_recovery

    query = "Explain how shared stories and symbols can coordinate collective action."
    events, sent = [], []

    def fail_basic_inquiry(*args, **kwargs):
        raise TimeoutError("controlled provider/retrieval exhaustion")

    def empty_recovery(actual_query):
        assert actual_query == query
        return {"response": "", "basis_explanation": ""}

    monkeypatch.setattr(main, "_basic_inquiry_response", fail_basic_inquiry)
    monkeypatch.setattr(main, "_fetch_terminal_recovery_context", lambda query: {})
    monkeypatch.setattr(
        main, "_basic_inquiry_provider_exhaustion_response",
        lambda *args, **kwargs: {},
    )
    monkeypatch.setattr(
        visitor_failure_recovery, "compose_visitor_failure_recovery",
        empty_recovery,
    )
    monkeypatch.setattr(
        main, "_emit_guide_outcome",
        lambda event, **fields: events.append((event, fields)),
    )

    async def receive():
        return {
            "type": "http.request",
            "body": json.dumps({"query": query}).encode("utf-8"),
            "more_body": False,
        }

    async def send(message):
        sent.append(message)

    asyncio.run(main._guide_outer_visitor_response_boundary(
        {
            "type": "http",
            "method": "POST",
            "path": "/api/query",
            "headers": [(b"content-type", b"application/json")],
        },
        receive,
        send,
    ))

    start = next(item for item in sent if item.get("type") == "http.response.start")
    body = b"".join(
        item.get("body", b"") for item in sent
        if item.get("type") == "http.response.body"
    )
    delivered = json.loads(body)

    assert start["status"] == 503
    assert delivered["ok"] is False
    assert delivered["response"]
    # The outer boundary may classify an exhausted helper as the originating
    # Basic Inquiry failure; the invariant is fail-closed delivery, not a
    # particular internal taxonomy label.
    assert delivered["error_type"] in {
        "basic_inquiry_failure",
        "answer_first_integrity_failure",
        "gold_star_v2_quality_floor_rejected",
    }
    # Fail-closed error envelopes need not carry the success-path answer_basis.
    assert "answer_basis" not in delivered or delivered["answer_basis"]["kind"] != "general_knowledge"
    correlation_id = delivered["request_correlation_id"]
    assert re.fullmatch(r"[0-9a-f]{32}", correlation_id or "")
    terminal = [
        fields for event, fields in events
        if event == "gold_star_request_terminal"
    ]
    assert len(terminal) == 1
    assert terminal[0]["request_id"] == correlation_id
    # HTTP status is asserted from the ASGI response above; terminal telemetry
    # intentionally records correlation/disposition, not the response status.
    telemetry = json.dumps(events).casefold()
    assert query.casefold() not in telemetry
    assert delivered["response"].casefold() not in telemetry
