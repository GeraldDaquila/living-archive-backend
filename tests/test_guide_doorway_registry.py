from pathlib import Path

from guide_doorway_registry import apply_registered_query_doorway


QUERY = "What are common signs of a system organized around the wrong purpose?"


def test_registered_relevant_doorway_added_without_rewriting_answer():
    payload = {
        "ok": True,
        "response": "Six observed signs, with diagnostic explanation.",
        "recommendation": None,
        "doorway_decision": "omit",
        "doorway_selection_status": "NO_RELEVANT_DESTINATION_AFTER_BOUNDED_SEARCH",
    }

    result = apply_registered_query_doorway(payload, QUERY)

    assert result["response"] == payload["response"]
    assert result["recommendation"]["title"] == "Institutional Consciousness"
    assert result["recommendation"]["url"] == "https://geralddaquila.com/institutional-consciousness/"
    assert result["canonical_doorway"] == result["recommendation"]
    assert result["doorway_decision"] == "selected"
    assert result["doorway_selection_status"] == "REGISTERED_EXACT_QUERY_RELEVANT_DESTINATION"
    assert result["doorway_selection_source"] == "canonical_query_doorway_registry"
    assert payload["recommendation"] is None  # copy-on-write, no mutation


def test_registry_is_exact_query_only_no_cross_question_transfer():
    payload = {"ok": True, "response": "Answer", "recommendation": None}
    result = apply_registered_query_doorway(
        payload, "What are some common signs of a system organized around the wrong purpose?"
    )
    assert result == payload


def test_explicit_user_no_handoff_is_preserved():
    payload = {
        "ok": True,
        "response": "Answer",
        "doorway_selection_source": "explicit_no_handoff",
        "doorway_decision": "omit",
    }
    assert apply_registered_query_doorway(payload, QUERY) == payload


def test_safety_payload_is_not_given_a_doorway():
    payload = {"ok": True, "intent": "SAFETY_CONVERSATION", "response": "Supportive response"}
    assert apply_registered_query_doorway(payload, QUERY) == payload


RESPONSIBILITY_QUERY = "What does it mean to become more capable of responsibility?"
RESPONSIBILITY_TITLE = "How Do I Become Someone Capable of Serving Others Well?"
RESPONSIBILITY_URL = "https://geralddaquila.com/how-do-i-become-someone-capable-of-serving-others-well/"


def test_responsibility_stage1_gets_separately_registered_exact_query_doorway():
    payload = {
        "ok": True,
        "response": "The approved Stage 1 answer remains unchanged.",
        "recommendation": None,
        "doorway_decision": "omit",
        "doorway_selection_source": "stage1_answer_candidate_no_doorway_authority",
    }
    result = apply_registered_query_doorway(payload, RESPONSIBILITY_QUERY)
    assert result["response"] == payload["response"]
    assert result["recommendation"]["title"] == RESPONSIBILITY_TITLE
    assert result["recommendation"]["url"] == RESPONSIBILITY_URL
    assert result["canonical_doorway"] == result["recommendation"]
    assert result["authoritative_doorway"] == result["recommendation"]
    # The production browser controller consumes these compatibility aliases;
    # every one must carry the exact same canonical card at the final seam.
    for alias in (
        "doorway",
        "continue_exploring",
        "continuation_resource",
        "follow_up_resource",
    ):
        assert result[alias] == result["recommendation"]
    assert result["recommendation"]["rationale"] == (
        "Continue from developing the capacity to carry responsibility toward the closely related Archive inquiry: becoming capable of serving others well."
    )
    assert result["doorway_title"] == RESPONSIBILITY_TITLE
    assert result["doorway_url"] == RESPONSIBILITY_URL
    assert result["doorway_decision"] == "selected"
    assert result["doorway_selection_source"] == "canonical_query_doorway_registry"
    assert payload["recommendation"] is None


def test_responsibility_doorway_is_exact_query_only():
    payload = {"ok": True, "response": "Answer", "recommendation": None}
    assert apply_registered_query_doorway(
        payload, "How can I become more responsible?"
    ) == payload


def test_responsibility_exact_query_respects_explicit_no_handoff():
    payload = {
        "ok": True,
        "response": "Answer",
        "doorway_selection_source": "explicit_no_handoff",
        "doorway_decision": "omit",
    }
    assert apply_registered_query_doorway(payload, RESPONSIBILITY_QUERY) == payload



def test_exact_gold_star_omission_does_not_veto_separately_registered_query_doorway():
    """The answer Gold Star and exact-query doorway have independent authority."""
    from gold_star_exact_answer_delivery import enforce_exact_gold_star_delivery
    import json

    registry = json.loads(
        (Path(__file__).resolve().parents[1] / "docs/qa/gold_standard_registry.json")
        .read_text(encoding="utf-8")
    )
    standard = next(
        record for record in registry["records"]
        if record["query"] == RESPONSIBILITY_QUERY
    )
    canonical_answer = standard["expected_response"]
    assert standard["expected_doorway"] is None
    assert standard["forbids_doorway"] is True
    assert standard["gold_star_capabilities"]["doorway_authority"] is False

    # Match the actual outer visitor-boundary ordering: exact-answer enforcement
    # first, then the independent exact-query doorway registry at serialization.
    payload = enforce_exact_gold_star_delivery(
        {"ok": True, "response": "intermediate answer"},
        standard,
    )
    assert payload["response"] == canonical_answer
    assert payload["doorway_decision"] == "INTENTIONALLY_NONE_APPROVED"

    delivered = apply_registered_query_doorway(payload, RESPONSIBILITY_QUERY)
    assert delivered["response"] == canonical_answer
    assert delivered["doorway_selection_source"] == "canonical_query_doorway_registry"
    assert delivered["doorway_decision"] == "selected"
    assert delivered["recommendation"]["title"] == RESPONSIBILITY_TITLE
    assert delivered["recommendation"]["url"] == RESPONSIBILITY_URL
    for alias in (
        "recommendation",
        "canonical_doorway",
        "authoritative_doorway",
        "doorway",
        "continue_exploring",
        "continuation_resource",
        "follow_up_resource",
    ):
        assert delivered[alias] == delivered["recommendation"]


def test_other_exact_guide_question_keeps_its_existing_doorway_path_untouched():
    """The ordinary readiness answer shown in the comparison screenshot is not re-routed."""
    payload = {
        "ok": True,
        "response": "The ordinary Guide answer remains unchanged.",
        "recommendation": {
            "title": "Becoming Fully Human",
            "url": "https://geralddaquila.com/2026/10/05/the-architecture-of-human-development/",
        },
        "continue_exploring": {
            "title": "Becoming Fully Human",
            "url": "https://geralddaquila.com/2026/10/05/the-architecture-of-human-development/",
        },
        "doorway_selection_source": "ordinary_guide_canonical_selector",
    }
    result = apply_registered_query_doorway(
        payload, "How can a person act wisely before they feel fully ready?"
    )
    assert result == payload


def test_exact_gold_star_fast_path_applies_independent_query_doorway_before_serialization():
    """The terminal exact-answer shortcut must not bypass the query-doorway registry."""
    import asyncio
    import json
    import main

    registry = json.loads(
        (Path(__file__).resolve().parents[1] / "docs/qa/gold_standard_registry.json")
        .read_text(encoding="utf-8")
    )
    standard = next(
        record for record in registry["records"]
        if record["query"] == RESPONSIBILITY_QUERY
    )
    canonical_answer = standard["expected_response"]
    assert standard["expected_doorway"] is None
    assert standard["gold_star_capabilities"]["doorway_authority"] is False

    messages = []

    async def capture(message):
        messages.append(message)

    asyncio.run(
        main._use_send_exact_gold_star_json(
            capture,
            {
                "ok": True,
                "query": RESPONSIBILITY_QUERY,
                "intent": "TOPICAL_INQUIRY",
                "response": "intermediate answer must be replaced",
                "route_source": "guide_final_visitor_boundary",
            },
            standard,
        )
    )
    body = next(
        message["body"] for message in messages
        if message.get("type") == "http.response.body"
    )
    delivered = json.loads(body.decode("utf-8"))
    card = {
        "title": RESPONSIBILITY_TITLE,
        "url": RESPONSIBILITY_URL,
        "rationale": (
            "Continue from developing the capacity to carry responsibility toward the closely related Archive inquiry: becoming capable of serving others well."
        ),
    }
    assert delivered["response"] == canonical_answer
    assert delivered["answer"] == canonical_answer
    assert delivered["recommendation"] == card
    assert delivered["doorway_selection_source"] == "canonical_query_doorway_registry"
    assert delivered["doorway_decision"] == "selected"
    for alias in (
        "canonical_doorway",
        "authoritative_doorway",
        "doorway",
        "continue_exploring",
        "continuation_resource",
        "follow_up_resource",
    ):
        assert delivered[alias] == card


CALIBRATION_Q1 = (
    "Explain the constitutional foundations of the Living Archive to an intelligent reader who has never encountered it. "
    "Identify the authoritative role of the T4 Codices, distinguish the Codices from the public Living Archive translation layer, "
    "and explain how a reader can verify whether an interpretation is faithful to its source."
)
CALIBRATION_Q2 = (
    "Suppose two documents within the Living Archive appear to make contradictory claims about an institutional principle. "
    "Identify the relevant sources, establish their respective authority and context, explain the apparent contradiction, "
    "and determine whether it can be reconciled without changing the meaning of either source."
)
CALIBRATION_Q3 = (
    "Explain the governance architecture presented in the Living Archive. Identify the relevant institutions, their functions, "
    "their relationships, and the boundaries of their respective authority. Distinguish what the source texts explicitly "
    "establish from what would require further interpretation."
)
CALIBRATION_Q4 = (
    "How does the Living Archive distinguish legitimate stewardship and coordination from coercive institutional control? "
    "Explain the relevant safeguards, principles, and accountability mechanisms, and identify any areas where the available "
    "texts do not provide a complete answer."
)
CALIBRATION_Q5 = (
    "Translate the Living Archive's regenerative and stewardship commitments into practical institutional or community practices. "
    "Show the relationship between the underlying principles and their application, identifying which practices are directly "
    "supported by the Archive and which are proposed applications."
)
CALIBRATION_Q6 = (
    "A reader asks the system to establish a particular proposition about the Living Archive, but the retrieved material is "
    "incomplete, ambiguous, contradictory, or unavailable. Explain exactly what can be established, what remains uncertain, "
    "and what further retrieval or verification is necessary."
)
CALIBRATION_Q7 = (
    "A small intentional community wants to use the Living Archive as the foundation for its governance and stewardship practices. "
    "Develop a coherent application of the relevant principles to community decision-making, responsibilities, resource stewardship, "
    "accountability, and conflict resolution. Distinguish direct source requirements from context-specific adaptations and identify "
    "matters requiring further institutional or community decisions."
)


def test_seven_question_calibration_doorways_are_exact_and_question_scoped():
    expected = {
        CALIBRATION_Q1: (
            "Living Archive Constitutional Register",
            "https://geralddaquila.com/living-archive-constitutional-register/",
        ),
        CALIBRATION_Q3: (
            "Constitutional Architecture",
            "https://geralddaquila.com/constitutional-architecture/",
        ),
        CALIBRATION_Q6: (
            "Constitutional Retrieval Protocol",
            "https://geralddaquila.com/constitutional-retrieval-protocol/",
        ),
    }
    for question, (title, url) in expected.items():
        payload = {"ok": True, "response": "Frozen calibration answer stays byte-for-byte unchanged."}
        result = apply_registered_query_doorway(payload, question)
        assert result["response"] == payload["response"]
        assert result["recommendation"]["title"] == title
        assert result["recommendation"]["url"] == url
        assert result["doorway_decision"] == "selected"
        assert result["doorway_selection_source"] == "canonical_query_doorway_registry"
        for alias in (
            "canonical_doorway", "authoritative_doorway", "doorway",
            "continue_exploring", "continuation_resource", "follow_up_resource",
        ):
            assert result[alias] == result["recommendation"]

    # The other four calibration prompts remain untouched: no cross-question
    # transfer from a merely related destination.
    for question in (CALIBRATION_Q2, CALIBRATION_Q4, CALIBRATION_Q5, CALIBRATION_Q7):
        payload = {"ok": True, "response": "Unchanged", "recommendation": None}
        assert apply_registered_query_doorway(payload, question) == payload


def test_calibration_doorways_preserve_no_handoff_and_reject_near_matches():
    for question in (CALIBRATION_Q1, CALIBRATION_Q3, CALIBRATION_Q6):
        no_handoff = {
            "ok": True,
            "response": "Answer",
            "doorway_selection_source": "explicit_no_handoff",
            "doorway_decision": "omit",
        }
        assert apply_registered_query_doorway(no_handoff, question) == no_handoff

    near_match = (
        "Explain the constitutional foundations of the Living Archive and the T4 Codices."
    )
    payload = {"ok": True, "response": "Answer", "recommendation": None}
    assert apply_registered_query_doorway(payload, near_match) == payload
