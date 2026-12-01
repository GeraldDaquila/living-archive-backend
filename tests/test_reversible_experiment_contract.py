"""Regression tests for reversible experiments and final doorway identity."""
import main
import reversible_experiment_contract as contract

Q = "A user asks for help turning a broad insight into a next step. How should the Guide offer a small, reversible experiment and a way to reflect on the result?"

def test_exact_case_delivers_baseline_stop_criteria_and_proportionate_learning():
    result = contract.apply_reversible_experiment_boundary(Q, {
        "response": "Weak.",
        "recommendation": {"title": "Stale", "url": "https://geralddaquila.com/stale/", "rationale": "Generic."},
        "canonical_doorway": {"title": "Wrong card", "url": "https://geralddaquila.com/wrong/"},
        "doorway_title": "Wrong card",
        "doorway_url": "https://geralddaquila.com/wrong/",
        "selected": [{"id": "stale", "title": "Stale", "url": "https://geralddaquila.com/stale/"}],
        "why_each": {"stale": "Stale rationale."},
    })
    answer = result["response"].lower()
    for term in (
        "working proposition", "testable in this form", "low-risk", "baseline",
        "observable signal", "no improvement", "stop condition", "stop early",
        "compare what happened with your baseline", "who was affected",
        "another change explain the result", "adjust one element",
        "rarely proves or disproves the broader insight", "repeated, consistent signals",
    ):
        assert term in answer
    assert result["doorway_decision"] == "omit"
    assert result["recommendation"] is None
    assert result["canonical_doorway"] is None
    assert result["doorway_title"] is None and result["doorway_url"] is None
    assert result["selected"] == [] and result["why_each"] == {}


def test_terminal_omission_clears_every_legacy_navigation_alias():
    aliases = (
        "recommendation", "recommendations", "canonical_doorway", "doorway",
        "authoritative_doorway", "canonical_recommendation", "archive_doorway",
        "recommendation_canonical_primary", "recommendation_canonical_secondary",
        "recommendation_canonical", "recommended_resource", "recommended_resources",
        "recommendation_title", "recommendation_url", "doorway_title", "doorway_url",
        "doorway_rationale", "doorway_resource_id", "doorway_id",
    )
    stale = {key: {"title": "Stale"} for key in aliases}
    stale.update({"query": Q, "selected": [{"id": "stale"}], "why_each": {"stale": "stale"}})

    result = contract.apply_reversible_experiment_boundary(Q, stale)

    for key in aliases:
        assert result[key] is None, f"stale doorway alias survived: {key}"
    assert result["selected"] == []
    assert result["why_each"] == {}
    assert result["doorway_decision"] == "omit"

def test_reflection_questions_are_distinct_block_headings_not_inline_numbered_prose():
    answer = contract.build_reversible_experiment_response()
    assert "### 3. Reflect after the trial" in answer
    lines = answer.splitlines()
    for heading in (
        "#### 1. What happened?",
        "#### 2. Who was affected?",
        "#### 3. What else could explain it?",
    ):
        index = lines.index(heading)
        assert index > 0 and lines[index - 1] == ""
        assert index + 1 < len(lines) and lines[index + 1] == ""
    assert "**Then decide:**" in answer
    assert "repeat the same trial, adjust one element, gather one more observation, or stop" in answer


def test_worked_example_is_concrete_bounded_and_not_presented_as_evidence():
    answer = contract.build_reversible_experiment_response()
    assert "**Worked example:**" in answer
    assert "one low-stakes conversation" in answer
    assert "ask one open question before offering your view" in answer
    assert "This tests one small practice, not whether the insight is universally true." in answer


def test_small_personal_trial_avoids_unnecessary_measurement():
    assert contract.is_reversible_experiment_question("How can I try a small reversible experiment to test an insight in daily practice?")
    assert "one conversation" in contract.build_reversible_experiment_response().lower()

def test_interpersonal_trial_respects_agency_and_unintended_costs():
    answer = contract.build_reversible_experiment_response().lower()
    assert "who else may be affected" in answer or "other people may be affected" in answer
    assert "respect their agency" in answer and "unwanted consequences" in answer

def test_ambiguous_outcome_is_not_treated_as_proof():
    answer = contract.build_reversible_experiment_response().lower()
    assert "another change explain the result" in answer
    assert "rarely proves or disproves the broader insight" in answer

def test_unrelated_question_does_not_trigger_family_contract():
    assert not contract.is_reversible_experiment_question("What is a reversible process in chemistry?")
    assert not contract.is_reversible_experiment_question("How do I reflect on a difficult conversation?")

def test_mismatched_nested_and_flat_doorway_aliases_fail_closed():
    result = main._enforce_final_doorway_identity({
        "recommendation": {"title": "Displayed", "url": "https://geralddaquila.com/card/", "rationale": "Relevant."},
        "canonical_doorway": {"title": "Other", "url": "https://geralddaquila.com/other/", "rationale": "Other."},
        "doorway_title": "Other", "doorway_url": "https://geralddaquila.com/other/", "doorway_decision": "selected",
    })
    assert result["recommendation"] is None and result["doorway_decision"] == "omit"

def test_consistent_identity_is_republished_across_aliases():
    item = {"title": "One", "url": "https://geralddaquila.com/one/", "rationale": "A distinct next step."}
    result = main._enforce_final_doorway_identity({"recommendation": item, "canonical_doorway": dict(item), "doorway_title": "One", "doorway_url": item["url"], "doorway_decision": "selected"})
    assert result["recommendation"] == result["canonical_doorway"] == result["authoritative_doorway"]
    assert result["doorway_title"] == "One"

def test_terminal_omission_cannot_be_reversed_by_stale_aliases():
    result = main._enforce_final_doorway_identity({"recommendation": {"title": "Stale", "url": "https://geralddaquila.com/stale/", "rationale": "Stale."}, "doorway_decision": "omit"})
    assert result["recommendation"] is None and result["doorway_decision"] == "omit"

def test_stable_resource_id_mismatch_fails_closed_even_when_title_and_url_match():
    item = {"title": "One", "url": "https://geralddaquila.com/one/", "resource_id": "wp-101", "rationale": "A distinct next step."}
    other = dict(item, resource_id="wp-202")
    result = main._enforce_final_doorway_identity({
        "recommendation": item, "canonical_doorway": other,
        "doorway_title": "One", "doorway_url": item["url"],
        "doorway_resource_id": "wp-101", "doorway_decision": "selected",
    })
    assert result["recommendation"] is None
    assert result["doorway_decision"] == "omit"

def test_final_identity_gate_clears_conflicting_adapter_without_rejudging_relevance():
    result = main._enforce_final_doorway_identity({
        "recommendation": {
            "title": "Related resource",
            "url": "https://geralddaquila.com/related/",
            "rationale": "This resource offers a related perspective on the question you have raised, and a useful next step if you would like to explore the topic further in the Living Archive.",
        },
        "doorway_decision": "selected",
        "selected": [{"id": "stale", "title": "Stale card", "url": "https://geralddaquila.com/stale/"}],
        "why_each": {"stale": "A stale generic continuation."},
    })
    assert result["recommendation"]["title"] == "Related resource"
    assert result["doorway_decision"] == "selected"
    assert result["selected"] == []
    assert result["why_each"] == {}

def test_selected_adapter_id_mismatch_is_cleared_without_displacing_canonical_doorway():
    item = {"title": "One", "url": "https://geralddaquila.com/one/", "resource_id": "wp-101", "rationale": "A distinct continuation."}
    result = main._enforce_final_doorway_identity({
        "recommendation": item,
        "selected": [{"id": "wp-202", "title": "One", "url": item["url"]}],
        "why_each": {"wp-202": "A different continuation."},
        "doorway_decision": "selected",
    })
    assert result["recommendation"]["resource_id"] == "wp-101"
    assert result["selected"] == []
    assert result["why_each"] == {}

def test_selected_only_adapter_is_normalized_into_the_canonical_doorway():
    result = main._enforce_final_doorway_identity({
        "selected": [{"id": "wp-101", "title": "One", "url": "https://geralddaquila.com/one/"}],
        "why_each": {"wp-101": "This resource offers a distinct, concrete practice for the next step."},
        "doorway_decision": "selected",
    })
    assert result["recommendation"]["title"] == "One"
    assert result["recommendation"]["resource_id"] == "wp-101"
    assert result["doorway_title"] == "One"
    assert result["doorway_url"] == "https://geralddaquila.com/one/"

def test_matching_first_card_cannot_hide_conflicting_later_card():
    item = {"title": "One", "url": "https://geralddaquila.com/one/", "resource_id": "wp-101", "rationale": "A distinct continuation."}
    result = main._enforce_final_doorway_identity({
        "recommendation": item,
        "selected": [
            {"id": "wp-101", "title": "One", "url": item["url"]},
            {"id": "wp-202", "title": "Different", "url": "https://geralddaquila.com/different/"},
        ],
        "why_each": {"wp-101": "A distinct continuation.", "wp-202": "A conflicting continuation."},
        "doorway_decision": "selected",
    })
    assert result["recommendation"]["title"] == "One"
    assert result["selected"] == []
    assert result["why_each"] == {}

def test_duplicate_matching_legacy_cards_collapse_to_one():
    item = {"title": "One", "url": "https://geralddaquila.com/one/", "resource_id": "wp-101", "rationale": "A distinct continuation."}
    result = main._enforce_final_doorway_identity({
        "recommendation": item,
        "selected": [
            {"id": "wp-101", "title": "One", "url": item["url"]},
            {"id": "wp-101", "title": "One", "url": item["url"]},
        ],
        "why_each": {"wp-101": "A distinct continuation."},
        "doorway_decision": "selected",
    })
    assert result["selected"] == [{"id": "wp-101", "title": "One", "url": item["url"]}]
    assert result["why_each"] == {"wp-101": "A distinct continuation."}

def test_conflicting_legacy_cards_without_nested_canonical_doorway_fail_closed():
    result = main._enforce_final_doorway_identity({
        "selected": [
            {"id": "wp-101", "title": "One", "url": "https://geralddaquila.com/one/"},
            {"id": "wp-202", "title": "Two", "url": "https://geralddaquila.com/two/"},
        ],
        "why_each": {"wp-101": "A distinct continuation.", "wp-202": "Another distinct continuation."},
        "doorway_decision": "selected",
    })
    assert result["recommendation"] is None
    assert result["doorway_decision"] == "omit"
    assert result["selected"] == []
    assert result["why_each"] == {}

def test_adapter_resource_id_conflict_is_rejected_without_nested_resource_id():
    item = {"title": "One", "url": "https://geralddaquila.com/one/", "rationale": "A distinct continuation."}
    result = main._enforce_final_doorway_identity({
        "recommendation": item,
        "selected": [
            {"id": "wp-101", "title": "One", "url": item["url"]},
            {"id": "wp-202", "title": "One", "url": item["url"]},
        ],
        "why_each": {"wp-101": "A distinct continuation.", "wp-202": "A second resource identity."},
        "doorway_decision": "selected",
    })
    assert result["recommendation"]["title"] == "One"
    assert result["selected"] == []
    assert result["why_each"] == {}


def test_verified_selection_with_standard_rationale_survives_final_identity_gate():
    item = {
        "title": "Applied Stewardship Program",
        "url": "https://geralddaquila.com/applied-stewardship/",
        "rationale": "This related Living Archive resource offers a further point of exploration.",
    }
    result = main._enforce_final_doorway_identity({
        "recommendation": item,
        "doorway_title": item["title"],
        "doorway_url": item["url"],
        "doorway_rationale": item["rationale"],
        "doorway_decision": "selected",
        "doorway_selection_status": "VERIFIED_RELEVANT_DESTINATION",
    })
    assert result["recommendation"]["title"] == item["title"]
    assert result["doorway_decision"] == "selected"



def test_title_url_only_verified_canonical_doorway_survives_identity_gate():
    item = {
        "title": "The Living Archive Navigator: Volume III – Knowledge & Sensemaking",
        "url": "https://geralddaquila.com/the-living-archive-navigator-volume-iii",
    }
    result = main._enforce_final_doorway_identity({
        "recommendation": item,
        "canonical_doorway": dict(item),
        "doorway_title": item["title"],
        "doorway_url": item["url"],
        "doorway_decision": "selected",
    })
    assert result["recommendation"]["title"] == item["title"]
    assert result["recommendation"]["rationale"]
    assert result["doorway_decision"] == "selected"

def test_final_json_boundary_emits_structured_experiment_and_terminal_omission():
    import asyncio
    import json

    sent = []

    async def capture(message):
        sent.append(message)

    asyncio.run(main._use_send_json(
        capture,
        {
            "query": Q,
            "response": ("To turn a broad insight into a next step, design an experiment that is small, reversible, and specific.\n\nFor example, if your insight is that you need more solitude to think clearly, the experiment:"),
            "recommendation": {
                "title": "Stale destination",
                "url": "https://geralddaquila.com/stale/",
                "rationale": "This resource offers a related perspective on the question you have raised, and a useful next step if you would like to explore the topic further in the Living Archive.",
            },
            "recommendations": [{"title": "Stale alias"}],
            "doorway": {"title": "Stale doorway"},
            "recommendation_title": "Stale title",
            "recommendation_url": "https://geralddaquila.com/stale/",
            "canonical_recommendation": {"title": "Stale canonical alias"},
            "archive_doorway": {"title": "Stale archive alias"},
            "recommended_resource": {"title": "Stale resource"},
        },
        status_code=200,
    ))
    body = next(item["body"] for item in sent if item["type"] == "http.response.body")
    payload = json.loads(body.decode("utf-8"))
    answer = payload["response"]
    assert "the experiment:" not in answer.lower()
    assert "### 1. Define the small experiment" in answer
    assert "### 2. Decide what would count before you begin" in answer
    assert "### 3. Reflect after the trial" in answer
    lines = answer.splitlines()
    for heading in (
        "#### 1. What happened?",
        "#### 2. Who was affected?",
        "#### 3. What else could explain it?",
    ):
        index = lines.index(heading)
        assert index > 0 and lines[index - 1] == ""
        assert index + 1 < len(lines) and lines[index + 1] == ""
    assert payload["doorway_decision"] == "omit"
    assert payload["recommendation"] is None
    for key in (
        "recommendations", "doorway", "recommendation_title", "recommendation_url",
        "canonical_recommendation", "archive_doorway", "recommended_resource",
        "recommended_resources", "canonical_doorway", "authoritative_doorway",
    ):
        assert payload[key] is None
    assert payload["selected"] == [] and payload["why_each"] == {}


def test_outermost_visitor_boundary_reasserts_contract_after_final_response_mutations():
    from pathlib import Path

    source = Path(main.__file__).read_text(encoding="utf-8")
    boundary_start = source.index("async def _guide_outer_visitor_response_boundary")
    terminal_floor = source.index(
        "safe_payload = general_guide_composition.apply_terminal_response_contract",
        boundary_start,
    )
    final_contract = source.index(
        "safe_payload = apply_reversible_experiment_boundary(query, safe_payload)",
        terminal_floor,
    )
    serialization = source.index("encoded = json.dumps(", final_contract)
    assert terminal_floor < final_contract < serialization
    gate = source[final_contract - 500:final_contract]
    assert "_terminal_exact_standard is None" in gate
    assert "SAFETY_INTERRUPT" in gate and "GLOSSARY_HANDOFF" in gate
    assert "handoff_pending" in gate


def test_exact_reversible_experiment_question_returns_before_provider_or_retrieval(monkeypatch):
    import asyncio
    import json

    monkeypatch.setattr(main, "classify_safety", lambda *args, **kwargs: None)
    monkeypatch.setattr(main._base, "_inquiry_profile", lambda query: {"risk": False})
    monkeypatch.setattr(main, "_hypothetical_safety_calibration_payload", lambda query: None)

    fastapi_called = False
    async def forbidden_fastapi(scope, receive, send):
        nonlocal fastapi_called
        fastapi_called = True
        raise AssertionError("reversible experiment fast path must not enter ordinary routing")

    monkeypatch.setattr(main, "_FASTAPI_APP", forbidden_fastapi)
    messages = []

    async def receive():
        return {
            "type": "http.request",
            "body": json.dumps({"query": Q}).encode("utf-8"),
            "more_body": False,
        }

    async def send(message):
        messages.append(message)

    asyncio.run(main._use_request_boundary(
        {"type": "http", "method": "POST", "path": "/api/query", "headers": []},
        receive,
        send,
    ))

    assert not fastapi_called
    raw = b"".join(
        message.get("body", b"")
        for message in messages
        if message.get("type") == "http.response.body"
    )
    payload = json.loads(raw.decode("utf-8"))
    assert payload["intent"] == "REVERSIBLE_EXPERIMENT"
    assert payload["response"] == contract.build_reversible_experiment_response()
    assert payload["doorway_decision"] == "omit"
    assert payload["recommendation"] is None
    assert payload["bypasses_retrieval"] is True
    assert payload["bypasses_provider_composition"] is True
