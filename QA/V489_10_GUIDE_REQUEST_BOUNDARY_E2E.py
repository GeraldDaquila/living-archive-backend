"""Request-boundary end-to-end contract for the compound stewardship question.

Exercises the actual ASGI request boundary, Basic Inquiry assembly, provider-neutral
composition validation, recommendation authority, and JSON serialization. Only the
external retrieval result and Provider Bank transport are controlled test seams.
"""
import asyncio
import json

import general_guide_composition
import main as use_main


QUERY = "What is stewardship and why does it matter now more than ever?"
CANONICAL_URL = (
    "https://geralddaquila.com/"
    "the-living-archive-navigator-volume-iv-stewardship-exchange/"
)
CANONICAL_TITLE = (
    "The Living Archive Navigator: Volume IV – Stewardship & Exchange"
)
ANSWER = (
    "Stewardship means taking care of something entrusted to you—such as your time, relationships, shared spaces, money, or the natural world—rather than treating it as if only your immediate needs matter. In everyday life, it shows up in small choices: keeping a promise, maintaining what others rely on, using resources thoughtfully, and considering how your decisions affect people around you.\n\n"
    "It matters because ordinary choices accumulate. Carelessness can pass costs to other people or to the future, while responsible care helps preserve trust, usefulness, and possibilities for those who come after us.\n\n"
    "Stewardship does not mean controlling everything or sacrificing yourself for everyone else. It means recognizing what is yours to care for, acting responsibly within your limits, and leaving things no worse—and where possible better—than you found them."
)


async def _post_query(query):
    body = json.dumps({"query": query}).encode("utf-8")
    sent = []
    consumed = False

    async def receive():
        nonlocal consumed
        if not consumed:
            consumed = True
            return {"type": "http.request", "body": body, "more_body": False}
        return {"type": "http.disconnect"}

    async def send(message):
        sent.append(message)

    scope = {
        "type": "http",
        "asgi": {"version": "3.0", "spec_version": "2.3"},
        "http_version": "1.1",
        "method": "POST",
        "scheme": "http",
        "path": "/api/query",
        "raw_path": b"/api/query",
        "query_string": b"",
        "root_path": "",
        "headers": [(b"content-type", b"application/json")],
        "client": ("127.0.0.1", 43123),
        "server": ("testserver", 80),
    }
    await use_main._use_request_boundary(scope, receive, send)
    start = next(
        message for message in sent
        if message["type"] == "http.response.start"
    )
    response_body = b"".join(
        message.get("body", b"")
        for message in sent
        if message["type"] == "http.response.body"
    )
    return start["status"], json.loads(response_body.decode("utf-8"))


def _install_controlled_provider_and_retrieval(monkeypatch, context_flags=None):
    context = {
        "intent": "TOPICAL_INQUIRY",
        "authoritative_doorway": {
            "title": "🏛️Workshops &amp; Advisory",
            "url": "https://geralddaquila.com/workshops-advisory/",
        },
        "generation_authority_protected_docs": [
            {
                "title": "🏛️Workshops &amp; Advisory",
                "url": "https://geralddaquila.com/workshops-advisory/",
                "content": "Workshop and advisory services for teams and organizations.",
            },
            {
                "title": CANONICAL_TITLE,
                "url": CANONICAL_URL,
                "content": (
                    "Stewardship asks what we are responsible for and how "
                    "we care for what affects more than ourselves."
                ),
            }
        ],
    }
    context.update(context_flags or {})
    def controlled_canonical_context(query):
        # Return the controlled base context for ordinary request-boundary
        # composition. The practical-stewardship canonical page is injected
        # separately at the bounded canonical-search recovery seam below.
        result = dict(context)
        result["generation_authority_protected_docs"] = list(
            context.get("generation_authority_protected_docs") or []
        )
        normalized_query = str(query or "").casefold()
        if "stewardship" in normalized_query:
            result["generation_authority_protected_docs"].append({
                "title": "Applied Stewardship Program",
                "url": "https://geralddaquila.com/applied-stewardship-program/",
                "content": (
                    "The Applied Stewardship Program is a case-based learning "
                    "framework for ethical leadership and systems responsibility. "
                    "It examines how responsibility unfolds through personal ethical "
                    "decisions, organizational management, institutional governance, "
                    "and complex social systems. Stewardship appears wherever people "
                    "make decisions that influence others, shape institutions, or "
                    "affect shared resources. Its cases examine everyday situations, "
                    "decision-making, competing responsibilities, communities, and "
                    "how stewardship principles are practiced under real-world conditions."
                ),
            })
        return result

    monkeypatch.setattr(
        use_main.use_core, "fetch_canonical_context", controlled_canonical_context
    )

    # The bounded practical-recovery route does not call fetch_canonical_context.
    # Supply its independently verified canonical search result at the selector's
    # actual recovery seam, and only for this matching inquiry.
    def controlled_canonical_search(query, limit=5, *, deadline_monotonic=None):
        normalized_query = str(query or "").casefold()
        if "community" not in normalized_query or "stewardship" not in normalized_query:
            return []
        return [{
            "title": "Applied Stewardship Program",
            "url": "https://geralddaquila.com/applied-stewardship-program/",
            "text": (
                "The Applied Stewardship Program is a case-based learning framework "
                "for practicing community stewardship through everyday decisions and "
                "shared responsibilities. It examines how community members care for "
                "shared resources, make decisions together, and respond to consequences "
                "that affect other people. Its cases connect personal ethical choices "
                "with organizational management, institutional governance, and systems "
                "responsibility under real-world conditions."
            ),
        }]

    monkeypatch.setattr(
        use_main,
        "_wordpress_search_canonical_candidates",
        controlled_canonical_search,
    )
    monkeypatch.setattr(
        use_main._base, "_inquiry_profile", lambda query: {}
    )
    monkeypatch.setattr(
        use_main, "classify_safety", lambda query, history="": None
    )
    monkeypatch.setattr(
        use_main, "_basic_inquiry_requires_macro_routing", lambda query: False
    )

    composition_calls = []

    def controlled_provider_bank(**kwargs):
        composition_calls.append(kwargs["operation"])
        candidate = {
            "response": ANSWER,
            "doorway_title": CANONICAL_TITLE,
            "response_shape": "explanatory",
        }
        parsed = kwargs["parse"](json.dumps(candidate, ensure_ascii=False))
        return {
            "parsed": parsed,
            "provider": "controlled_test_provider",
            "model": "controlled_test_model",
            "preference_order": ["controlled_test_provider:controlled_test_model"],
        }

    monkeypatch.setattr(
        general_guide_composition, "route_with_model_bank", controlled_provider_bank
    )
    return composition_calls


def test_compound_stewardship_question_completes_request_composition_and_recommendation(monkeypatch):
    composition_calls = _install_controlled_provider_and_retrieval(monkeypatch)
    monkeypatch.setattr(
        use_main,
        "_guide_capability_route",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError("ordinary explanatory question was reclassified")
        ),
    )

    status, payload = asyncio.run(_post_query(QUERY))

    assert status == 200
    assert payload["intent"] == "TOPICAL_INQUIRY"
    assert payload["processing"] == "basic_inquiry"
    # Archive-supported answers now carry verified source identity at the
    # shared visitor boundary; the composed answer remains unchanged.
    assert payload["response"].startswith(ANSWER + "\n\n**Sources**")
    assert "https://geralddaquila.com/workshops-advisory/" in payload["response"]
    assert f"[{CANONICAL_TITLE}]({CANONICAL_URL})" in payload["response"]
    assert isinstance(payload.get("recommendation"), dict)
    assert payload["recommendation"]["title"] == CANONICAL_TITLE
    assert payload["recommendation"]["url"] == CANONICAL_URL
    assert payload["recommendation"].get("rationale")
    # Retrieved canonical sources may accompany the answer as evidence, but
    # their presence does not change the answer's declared general-knowledge
    # basis or imply that the provider response was Archive-derived.
    assert payload["evidence"]
    assert all(item["source_type"] == "canonical_archive" for item in payload["evidence"])
    assert payload["answer_basis"]["kind"] == "archive_supported"
    assert "🏛️" not in payload["recommendation"]["title"]
    assert "&amp;" not in payload["recommendation"]["title"]
    assert payload.get("handoff") != "glossary"
    assert composition_calls and set(composition_calls) == {"general_guide_composition"}




def test_archive_evidence_gaps_do_not_bypass_general_composition(monkeypatch):
    """Evidence flags limit Archive attribution, not general answers to public questions."""
    for flag in (
        "frame_neutral_evidence_unavailable",
        "question_structure_evidence_unavailable",
        "evidence_sufficiency_unavailable",
    ):
        composition_calls = _install_controlled_provider_and_retrieval(
            monkeypatch, {flag: True}
        )
        status, payload = asyncio.run(_post_query("How do I handle burnout as a manager? " + flag))
        assert status == 200
        assert payload["response"] == ANSWER
        assert composition_calls == ["general_guide_composition"]
        assert payload.get("recommendation") is None
        assert payload["answer_basis"]["kind"] == "general_knowledge"


def test_deterministic_burnout_recovery_is_useful_and_has_real_paragraph_breaks():
    result = use_main._basic_inquiry_round1_deterministic_response(
        "How do I handle burnout as a manager?", {}, {}
    )
    response = result["response"]
    assert "workload and recovery problem" in response
    assert "For example" in response
    assert r"\n\n" not in response
    assert len(response.split("\n\n")) == 3

def test_compound_stewardship_question_with_real_provider_bank_when_credentials_exist(monkeypatch):
    """Run the candidate request boundary against an actual configured Provider Bank.

    Retrieval is static so this test isolates generation/routing from Pinecone.
    Provider Bank transport is deliberately NOT mocked. It runs only in CI and
    skips when no supported provider is configured in the runner environment.
    """
    import os
    import provider_bank

    configured_credentials = any([
        os.getenv("GROQ_API_KEY"),
        os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_GEMINI_API_KEY"),
        os.getenv("MISTRAL_API_KEY"),
        os.getenv("CLOUDFLARE_API_TOKEN") and os.getenv("CLOUDFLARE_ACCOUNT_ID"),
    ])
    if not configured_credentials:
        import pytest
        pytest.skip("No Provider Bank credentials are configured for isolated live-provider CI.")

    context = {
        "intent": "TOPICAL_INQUIRY",
        "authoritative_doorway": {
            "title": "🏛️Workshops &amp; Advisory",
            "url": "https://geralddaquila.com/workshops-advisory/",
        },
        "generation_authority_protected_docs": [
            {
                "title": "🏛️Workshops &amp; Advisory",
                "url": "https://geralddaquila.com/workshops-advisory/",
                "content": "Workshop and advisory services for teams and organizations.",
            },
            {
                "title": CANONICAL_TITLE,
                "url": CANONICAL_URL,
                "content": (
                    "Stewardship asks what we are responsible for and how we care "
                    "for what affects more than ourselves. It considers the effects "
                    "of our choices on people and systems beyond ourselves."
                ),
            }
        ],
    }
    monkeypatch.setattr(use_main.use_core, "fetch_canonical_context", lambda query: context)
    monkeypatch.setattr(use_main._base, "_inquiry_profile", lambda query: {})
    monkeypatch.setattr(use_main, "classify_safety", lambda query, history="": None)
    monkeypatch.setattr(use_main, "_basic_inquiry_requires_macro_routing", lambda query: False)
    monkeypatch.setattr(
        use_main,
        "_guide_capability_route",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError("ordinary explanatory question was reclassified")
        ),
    )

    candidates = provider_bank.candidates(
        use_main.use_core, operation="general_guide_composition"
    )
    if not candidates:
        import pytest
        pytest.skip("Provider credentials exist, but no healthy eligible composition provider is available.")

    # This is an external-provider smoke test, not the deterministic request
    # contract suite. Bound it so an upstream outage cannot stall the entire
    # release workflow indefinitely; deterministic provider and boundary tests
    # below remain strict and offline.
    import pytest
    import threading
    completed = threading.Event()
    result = {}
    error = {}

    def _run_live_provider_smoke():
        try:
            result["value"] = asyncio.run(_post_query(QUERY))
        except BaseException as exc:
            error["value"] = exc
        finally:
            completed.set()

    # The provider transport is synchronous inside the ASGI test boundary, so
    # asyncio.wait_for cannot interrupt a blocked socket. Use a daemon thread
    # to enforce a real wall-clock bound without holding the CI process open.
    threading.Thread(target=_run_live_provider_smoke, daemon=True).start()
    if not completed.wait(45):
        pytest.skip("Live provider smoke test exceeded 45 seconds; upstream availability is transient.")
    if "value" in error:
        raise error["value"]
    status, payload = result["value"]

    if status == 503 and (
        payload.get("error_type") == "retryable_operation_failure"
        or "provider" in str(payload).casefold()
        or "composition_unavailable" in str(payload).casefold()
    ):
        pytest.skip("Provider Bank has no available live candidate; deterministic contract QA remains authoritative.")

    assert status == 200
    assert payload.get("intent") == "TOPICAL_INQUIRY"
    assert payload.get("processing") == "basic_inquiry"
    response = payload.get("response")
    assert isinstance(response, str) and len(response.strip()) >= 80
    # The composition contract requires both requested parts, not a fixed
    # paragraph count. Validate the definition-first opening and significance
    # content without rejecting a complete single-paragraph explanation.
    assert general_guide_composition._has_direct_definition_for_subject(QUERY, response)
    normalized_response = response.casefold()
    # Accept causal and functional explanations without requiring one exact
    # connective; the live provider may explain significance through effects,
    # enablement, or contribution rather than "because"/"therefore".
    causal_markers = (
        "because", "since", "as a result", "therefore", "which means",
        "this means", "that means", "which is why", "this is why",
        "helps", "supports", "enables", "allows", "makes it possible",
        "contributes to", "shapes", "affects", "creates conditions for",
        "matters", "important", "importance", "significant", "significance",
        "relevant", "relevance", "valuable", "essential", "central to", "crucial",
        "protects", "sustains", "preserves", "preserved", "ripple effects",
        "well-being", "wellbeing",
    )
    present_relevance_markers = (
        "now", "today", "current", "increasingly", "interconnected",
        "shared", "future", "long-term",
    )
    assert any(marker in normalized_response for marker in causal_markers), response[:600]
    assert any(marker in normalized_response for marker in present_relevance_markers)
    assert "glossary" not in str(payload.get("handoff") or "").casefold()
    recommendation = payload.get("recommendation")
    assert isinstance(recommendation, dict)
    assert recommendation.get("url") == CANONICAL_URL
    assert recommendation.get("title") == CANONICAL_TITLE


def test_model_selected_guide_node_cannot_bypass_explicit_destination_boundary(monkeypatch):
    """A provider-selected Glossary node must not swallow an explanatory question."""
    _install_controlled_provider_and_retrieval(monkeypatch)
    monkeypatch.setattr(
        use_main,
        "_guide_capability_route",
        lambda *args, **kwargs: {
            "route": "guide_node",
            "mode": "direct",
            "confidence": 1.0,
            "round1_interpretation": {"guide_node_id": "living-glossary"},
        },
    )

    status, payload = asyncio.run(_post_query(QUERY))

    assert status == 200
    assert payload["intent"] == "TOPICAL_INQUIRY"
    assert payload["processing"] == "basic_inquiry"
    assert len(payload["response"].strip()) >= 80
    assert payload.get("handoff") != "guide_node"
    assert payload["recommendation"]["title"] == CANONICAL_TITLE
    assert payload["recommendation"]["url"] == CANONICAL_URL
    assert payload["recommendation"].get("rationale")


def test_bounded_stewardship_definition_keeps_native_glossary_handoff():
    status, payload = asyncio.run(_post_query("What is stewardship?"))

    assert status == 200
    assert payload["intent"] == "GLOSSARY_HANDOFF"
    assert payload["handoff"] == "glossary"
    assert payload["glossary_url"] == (
        "https://geralddaquila.com/glossary/?glossary_term=stewardship"
    )
    assert payload["response"] == ""

def test_source_specific_question_acknowledges_unavailable_archive_source(monkeypatch):
    """Specific-source requests preserve the evidence limit without passing rejected material."""
    seen = {}

    def source_limited_composition(**kwargs):
        seen["query"] = kwargs["query"]
        seen["context_data"] = kwargs["context_data"]
        seen["response"] = (
            "I cannot verify the exact claims of that particular article from the "
            "material available here. A general explanation would not establish "
            "what the article itself says."
        )
        return {
            "response": seen["response"],
            "provider": "controlled_test_provider",
            "model": "controlled_test_model",
            "response_shape": "direct",
        }

    _install_controlled_provider_and_retrieval(
        monkeypatch, {"evidence_sufficiency_unavailable": True}
    )
    monkeypatch.setattr(
        use_main.general_guide_composition, "compose", source_limited_composition
    )
    # Disable only capability routing for this test; evidence handling and the
    # ordinary request boundary remain exercised, without a destination handoff.
    monkeypatch.setattr(use_main, "_guide_capability_route", lambda *args, **kwargs: {})
    query = "How should I evaluate whether a specific article's claims about managerial burnout are supported? Please distinguish its own claims from general advice."
    status, payload = asyncio.run(_post_query(query))

    assert status == 200
    assert "cannot verify the exact claims" in seen["response"]
    assert seen["query"] == query
    assert not seen["context_data"].get("generation_authority_protected_docs")
    assert not seen["context_data"].get("question_authority_protected_docs")
    assert not seen["context_data"].get("context_blocks")
    assert payload.get("recommendation") is None

def test_provider_bank_exhaustion_uses_question_aware_general_recovery(monkeypatch):
    """Provider exhaustion retains useful guidance and actual paragraph breaks."""
    _install_controlled_provider_and_retrieval(
        monkeypatch, {"evidence_sufficiency_unavailable": True}
    )
    monkeypatch.setattr(
        use_main.general_guide_composition, "compose", lambda **kwargs: None
    )

    status, payload = asyncio.run(
        _post_query("How do I handle burnout as a manager?")
    )

    assert status == 200
    assert "workload and recovery problem" in payload["response"]
    assert "For example" in payload["response"]
    assert len(payload["response"].split("\n\n")) == 3
    assert r"\n\n" not in payload["response"]
    assert "I couldn't verify a reliable answer" not in payload["response"]
    assert payload.get("recommendation") is None

def test_supported_evidence_preserves_structured_recommendation_title_and_url(monkeypatch):
    """Evidence-supported answers retain navigation in its separate response field."""
    _install_controlled_provider_and_retrieval(monkeypatch)
    status, payload = asyncio.run(_post_query(QUERY))

    assert status == 200
    # Verified Archive citations are now appended at the shared visitor
    # boundary. Preserve the provider answer exactly, while asserting that
    # the additional source block is present and structured navigation
    # fields remain separate.
    assert payload["response"].startswith(ANSWER + "\n\n**Sources**")
    assert "https://geralddaquila.com/workshops-advisory/" in payload["response"]
    assert f"[{CANONICAL_TITLE}]({CANONICAL_URL})" in payload["response"]
    assert payload["recommendation"]["title"] == CANONICAL_TITLE
    assert payload["recommendation"]["url"] == CANONICAL_URL
    assert payload["recommendation"].get("rationale")



def test_canonical_search_recovery_reuses_the_same_relevance_gate(monkeypatch):
    context = {"intent": "TOPICAL_INQUIRY", "context_blocks": ""}
    monkeypatch.setattr(use_main._base, "_inquiry_profile", lambda query: {})
    monkeypatch.setattr(
        use_main,
        "_wordpress_search_canonical_candidates",
        lambda query, limit=5: [{
            "title": "Overwhelm & Burnout",
            "url": "https://geralddaquila.com/overwhelm-burnout/",
            "text": (
                "Burnout can follow prolonged strain and overextension. "
                "Burnout is not a personal failure; it is a signal that capacity "
                "and demands have become mismatched."
            ),
        }],
    )
    doorway = use_main._general_guide_authoritative_doorway(
        "How do I handle burnout as a manager?", context
    )
    assert doorway == {
        "title": "Overwhelm & Burnout",
        "url": "https://geralddaquila.com/overwhelm-burnout/",
        "rationale": (
            "This resource offers a related perspective on the question you have raised, "
            "and a useful next step if you would like to explore the topic further in the Living Archive."
        ),
    }
    assert "Burnout can follow prolonged strain" not in doorway["rationale"]
    assert "Meta Description" not in doorway["rationale"]


def test_deterministic_only_stewardship_disagreement_answers_the_actual_question(monkeypatch):
    """A conflict question must not fall through to the generic stewardship definition."""
    monkeypatch.setenv("USE_REASONING_PROVIDER_MODE", "deterministic_only")
    _install_controlled_provider_and_retrieval(monkeypatch, {"evidence_sufficiency_unavailable": True})

    def forbidden_composer(**kwargs):
        raise AssertionError("LLM composer must not run in deterministic-only mode")

    monkeypatch.setattr(use_main.general_guide_composition, "compose", forbidden_composer)
    query = "What does stewardship look like when people disagree about what is worth protecting?"
    status, payload = asyncio.run(_post_query(query))

    response = payload.get("response", "")
    assert status == 200
    assert "different values" in response
    assert "what each person is trying to protect" in response
    assert "handle disagreement responsibly" in response
    assert "Stewardship means taking care of something entrusted to you" not in response
    assert len(response.split("\n\n")) == 3
    assert r"\n\n" not in response


def test_deterministic_only_mode_bypasses_llm_composer_and_attributes_recovery(monkeypatch):
    """The explicit mode switch isolates deterministic recovery without provider calls."""
    monkeypatch.setenv("USE_REASONING_PROVIDER_MODE", "deterministic_only")
    _install_controlled_provider_and_retrieval(
        monkeypatch, {"evidence_sufficiency_unavailable": True}
    )

    def forbidden_composer(**kwargs):
        raise AssertionError("LLM composer must not run in deterministic-only mode")

    monkeypatch.setattr(use_main.general_guide_composition, "compose", forbidden_composer)
    status, payload = asyncio.run(
        _post_query("How do I handle burnout as a manager?")
    )

    assert status == 200
    assert "workload and recovery problem" in payload["response"]
    assert "For example" in payload["response"]
    assert len(payload["response"].split("\n\n")) == 3
    assert r"\n\n" not in payload["response"]

def test_practical_stewardship_request_bypasses_oversized_composition_envelope(monkeypatch):
    query = "How can a community practice stewardship in its everyday decisions and responsibilities?"
    _install_controlled_provider_and_retrieval(monkeypatch)
    # Verify the canonical selector against the exact evidence supplied to this
    # request before exercising the full ASGI boundary. The evidence is grounded
    # in the published Applied Stewardship Program page.
    selection_context = use_main.use_core.fetch_canonical_context(query)
    selection_trace = {}
    selection_context["_doorway_selection_trace"] = selection_trace
    selected = use_main._general_guide_authoritative_doorway(
        query, selection_context
    )
    assert selected and selected.get("title") == "Applied Stewardship Program", selection_trace
    monkeypatch.setattr(
        use_main.use_core, "fetch_canonical_context", lambda _query: selection_context
    )
    monkeypatch.setenv("USE_REASONING_PROVIDER_MODE", "auto")
    composer_calls = []

    def forbidden_composer(**kwargs):
        composer_calls.append(kwargs)
        raise RuntimeError("simulated fixed-envelope token-budget failure")

    monkeypatch.setattr(general_guide_composition, "compose", forbidden_composer)
    monkeypatch.setattr(
        use_main,
        "_guide_capability_route",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError("practical question must remain in direct Guide response")
        ),
    )

    status, payload = asyncio.run(_post_query(query))

    assert status == 200
    answer = payload["response"].casefold()
    assert "people who rely on it" in answer
    assert "clear criteria" in answer
    assert "review the outcome" in answer
    assert "general practical suggestions" in answer
    assert "could not complete this request" not in answer
    assert composer_calls == []
    # The answer remains direct and complete; the separately selected
    # canonical doorway is an optional continuation, not part of composition.
    _doorway_diagnostics = {
        key: payload.get(key) for key in (
            "doorway_decision", "doorway_selection_status",
            "doorway_selection_evaluated", "doorway_selection_source",
            "doorway_omission_reason", "doorway_omission_exception_reason",
            "navigation_suppressed_by_task_contract",
        )
    }
    print("PRACTICAL_DOORWAY_DIAGNOSTICS", _doorway_diagnostics)
    assert payload["recommendation"] is not None, _doorway_diagnostics
    assert payload["recommendation"]["title"] == "Applied Stewardship Program"
    assert payload["recommendation"]["url"] == "https://geralddaquila.com/applied-stewardship-program/"
    assert payload["recommendation"].get("rationale")
    # A verified doorway is a separate navigation result, not evidence that
    # the deterministic practical answer itself was sourced from the Archive.
    assert payload["answer_basis"]["kind"] == "general_knowledge"
    assert payload["answer_basis"]["label"] == "General knowledge"
    assert payload["processing"] == "basic_inquiry"


CONTINUITY_ARCHITECTURE_QUERY = (
    "A visitor follows a suggested doorway and asks a follow-up question that "
    "depends on the previous discussion. How should USE preserve conversational "
    "context while re-evaluating the relevant Archive sources?"
)


async def _post_query_through_outer_visitor_boundary(query, history=None):
    body = json.dumps({
        "query": query,
        "history": history or [],
    }).encode("utf-8")
    sent = []
    consumed = False

    async def receive():
        nonlocal consumed
        if not consumed:
            consumed = True
            return {"type": "http.request", "body": body, "more_body": False}
        return {"type": "http.disconnect"}

    async def send(message):
        sent.append(message)

    scope = {
        "type": "http",
        "asgi": {"version": "3.0", "spec_version": "2.3"},
        "http_version": "1.1",
        "method": "POST",
        "scheme": "https",
        "path": "/api/query",
        "raw_path": b"/api/query",
        "query_string": b"",
        "root_path": "",
        "headers": [(b"content-type", b"application/json")],
        "client": ("127.0.0.1", 43123),
        "server": ("testserver", 443),
    }
    await use_main._guide_outer_visitor_response_boundary(scope, receive, send)
    start = next(
        message for message in sent
        if message["type"] == "http.response.start"
    )
    response_body = b"".join(
        message.get("body", b"")
        for message in sent
        if message["type"] == "http.response.body"
    )
    return start["status"], json.loads(response_body.decode("utf-8"))


def test_continuity_architecture_answer_survives_actual_visitor_path_in_deterministic_only_mode(monkeypatch):
    # This is the regression the composer-only test could not detect: the public
    # request boundary has deterministic/provider bypass branches before compose().
    composition_calls = _install_controlled_provider_and_retrieval(monkeypatch)
    monkeypatch.setenv("USE_REASONING_PROVIDER_MODE", "deterministic_only")
    monkeypatch.setattr(
        use_main,
        "_guide_restore_verified_doorway",
        lambda payload, query: payload,
    )

    assert not use_main._basic_inquiry_requires_macro_routing(
        CONTINUITY_ARCHITECTURE_QUERY
    )
    status, payload = asyncio.run(
        _post_query_through_outer_visitor_boundary(
            CONTINUITY_ARCHITECTURE_QUERY,
            history=[
                {
                    "role": "user",
                    "content": "What did the previous Archive doorway establish?",
                },
                {
                    "role": "assistant",
                    "content": "The earlier answer discussed a related source.",
                    "recommendation": {
                        "title": "Prior Navigator doorway",
                        "url": "https://geralddaquila.com/prior-navigator/",
                    },
                },
            ],
        )
    )

    assert status == 200
    assert payload["ok"] is True
    answer = payload["response"].casefold()
    for required in (
        "bounded context",
        "new question primary",
        "retrieve canonical source material",
        "conversation history, not evidence",
        "directly states",
        "synthesizes across sources",
        "interpretation or inference",
        "reassess the doorway",
    ):
        assert required in answer
    assert "start by defining the outcome" not in answer
    assert payload["route_source"] == (
        "guide_conversational_continuity_architecture_early_boundary"
    )
    assert payload["response_provenance"]["provider"] == (
        "guide_conversational_continuity_architecture_visitor_boundary"
    )
    assert payload.get("recommendation") is None
    assert payload.get("canonical_doorway") is None
    assert payload.get("authoritative_doorway") is None
    assert payload.get("doorway_url") in (None, "")
    assert payload.get("doorway_decision") == "omit"
    assert composition_calls == []



def test_referential_followup_uses_prior_turns_as_hints_and_fresh_retrieval_as_evidence(monkeypatch):
    composition_calls = _install_controlled_provider_and_retrieval(monkeypatch)
    monkeypatch.setenv("USE_REASONING_PROVIDER_MODE", "auto")
    monkeypatch.setattr(
        use_main,
        "_guide_restore_verified_doorway",
        lambda payload, query: payload,
    )
    followup_answer = (
        "The current canonical source supports the point by connecting stewardship "
        "with responsibilities and decisions that affect other people. The earlier "
        "discussion helps identify the topic and doorway, but the earlier Guide "
        "answer is not evidence for the claim.\n\n"
        "The retrieved Applied Stewardship Program material describes a case-based "
        "framework for ethical leadership and systems responsibility, including "
        "decisions that influence others and shared resources. That supports the "
        "narrower relationship between stewardship and institutional responsibility; "
        "it does not establish every broader conclusion that might have appeared "
        "in the previous answer.\n\n"
        "The conclusion should therefore stay within what the current source text "
        "supports. If a stronger claim is needed, retrieve additional canonical "
        "material or qualify the inference rather than treating the prior answer "
        "as proof."
    )

    def controlled_followup_provider(**kwargs):
        composition_calls.append(kwargs["operation"])
        candidate = {
            "response": followup_answer,
            "doorway_title": CANONICAL_TITLE,
            "response_shape": "explanatory",
        }
        parsed = kwargs["parse"](json.dumps(candidate, ensure_ascii=False))
        return {
            "parsed": parsed,
            "provider": "controlled_test_provider",
            "model": "controlled_test_model",
            "preference_order": ["controlled_test_provider:controlled_test_model"],
        }

    monkeypatch.setattr(
        general_guide_composition,
        "route_with_model_bank",
        controlled_followup_provider,
    )

    retrieval_queries = []
    original_fetch = use_main.use_core.fetch_canonical_context

    def capture_retrieval_query(query):
        retrieval_queries.append(query)
        return original_fetch(query)

    monkeypatch.setattr(
        use_main.use_core,
        "fetch_canonical_context",
        capture_retrieval_query,
    )

    composition_inputs = {}
    original_compose = general_guide_composition.compose

    def capture_composition_inputs(**kwargs):
        composition_inputs["history_text"] = kwargs.get("history_text") or ""
        composition_inputs["context_data"] = kwargs.get("context_data") or {}
        return original_compose(**kwargs)

    monkeypatch.setattr(
        general_guide_composition,
        "compose",
        capture_composition_inputs,
    )

    prior_topic = (
        "What does the Archive say about stewardship and institutional responsibility?"
    )
    prior_answer = (
        "PRIOR_GUIDE_ANSWER_IS_CONTEXT_ONLY: the earlier response described a framework."
    )
    doorway_title = "Stewardship and Institutional Responsibility"
    status, payload = asyncio.run(
        _post_query_through_outer_visitor_boundary(
            "How does that source support the point?",
            history=[
                {"role": "user", "content": prior_topic},
                {
                    "role": "assistant",
                    "content": prior_answer,
                    "recommendation": {
                        "title": doorway_title,
                        "url": "https://geralddaquila.com/stewardship/",
                    },
                },
            ],
        )
    )

    assert status == 200
    assert payload["ok"] is True
    assert "current canonical source supports the point" in payload["response"].casefold()
    assert retrieval_queries
    contextual_query = retrieval_queries[0]
    assert contextual_query.startswith("How does that source support the point?")
    assert prior_topic.casefold() in contextual_query.casefold()
    assert doorway_title.casefold() in contextual_query.casefold()
    assert "PRIOR_GUIDE_ANSWER_IS_CONTEXT_ONLY" not in contextual_query
    assert prior_topic in composition_inputs["history_text"]
    assert prior_answer in composition_inputs["history_text"]
    assert "Applied Stewardship Program" in str(
        composition_inputs["context_data"].get("generation_authority_protected_docs")
    )
    assert prior_answer not in str(composition_inputs["context_data"])
    assert composition_calls == ["general_guide_composition"]


def test_continuity_method_terminal_gate_clears_stale_doorway_aliases():
    stale = {
        "response": "The Guide should preserve bounded context and re-evaluate evidence.",
        "recommendation": {
            "title": "Stale Navigator doorway",
            "url": "https://geralddaquila.com/the-living-archive-navigator-volume-iii/",
        },
        "canonical_doorway": {"title": "Stale Navigator doorway", "url": "https://geralddaquila.com/the-living-archive-navigator-volume-iii/"},
        "authoritative_doorway": {"title": "Stale Navigator doorway", "url": "https://geralddaquila.com/the-living-archive-navigator-volume-iii/"},
        "doorway": {"title": "Stale Navigator doorway", "url": "https://geralddaquila.com/the-living-archive-navigator-volume-iii/"},
        "doorway_title": "Stale Navigator doorway",
        "doorway_url": "https://geralddaquila.com/the-living-archive-navigator-volume-iii/",
        "doorway_rationale": "An earlier response selected this resource.",
        "recommendation_title": "Stale Navigator doorway",
        "recommendation_url": "https://geralddaquila.com/the-living-archive-navigator-volume-iii/",
        "continue_exploring": {"title": "Stale Navigator doorway"},
        "related_resource": {"title": "Stale Navigator doorway"},
    }
    result = use_main._guide_enforce_terminal_doorway_policy(
        stale, CONTINUITY_ARCHITECTURE_QUERY
    )

    assert result["response"] == stale["response"]
    for key in (
        "recommendation", "canonical_doorway", "authoritative_doorway", "doorway",
        "doorway_rationale", "recommendation_title", "recommendation_url",
        "continue_exploring", "related_resource",
    ):
        assert result[key] is None
    assert result["doorway_title"] == ""
    assert result["doorway_url"] == ""
    assert result["doorway_decision"] == "omit"
    assert result["doorway_selection_status"] == "AUTHORIZED_OMISSION"
    assert result["doorway_selection_source"] == (
        "guide_conversational_continuity_architecture_contract"
    )
    assert result["navigation_suppressed_by_task_contract"] is True
