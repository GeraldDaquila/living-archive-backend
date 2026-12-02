from conversational_continuity_contract import build_conversational_continuity_instruction


def test_no_history_adds_no_continuity_instruction():
    assert build_conversational_continuity_instruction("What is the claim?", "") == ""


def test_followup_instruction_separates_context_from_evidence():
    instruction = build_conversational_continuity_instruction(
        "How does that source support the point?",
        "visitor: What does the doorway mean?\nGuide: The page suggests a framework."
    )
    assert "resolve references" in instruction
    assert "Repetition in an earlier Guide answer does not turn a claim into verified evidence" in instruction
    assert "Re-evaluate Archive evidence for the current question" in instruction
    assert "Treat an earlier doorway as a navigation lead, not as proof" in instruction
    assert "Do not claim persistent memory across sessions" in instruction


def test_instruction_requires_current_scope_and_source_support():
    instruction = build_conversational_continuity_instruction(
        "Does the cited Archive passage actually establish that conclusion?",
        "visitor: Explain the topic.\nGuide: The Archive describes a related concept."
    )
    for required in (
        "changes the claim, scope, domain, time frame",
        "Correct, qualify, or set aside a prior premise",
        "Distinguish direct source statements from cross-source synthesis and interpretation",
        "verified public Archive destination",
        "ask one focused clarification",
    ):
        assert required in instruction


def test_absent_question_adds_no_instruction():
    assert build_conversational_continuity_instruction("", "Guide: prior answer") == ""


def test_existing_composer_injects_the_contract_before_recent_history():
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "general_guide_composition.py").read_text(
        encoding="utf-8"
    )
    assert "from conversational_continuity_contract import build_conversational_continuity_instruction" in source
    assert "build_conversational_continuity_instruction(question, history_text)" in source
    assert source.index("build_conversational_continuity_instruction(question, history_text)") < source.index(
        'f"Recent conversation context, if any:'
    )


def test_unrelated_new_question_does_not_inherit_followup_instruction():
    assert build_conversational_continuity_instruction(
        "What is the capital of France?",
        "visitor: Tell me about the Archive doorway.\nGuide: It introduces a topic."
    ) == ""


def test_followup_references_activate_the_instruction():
    assert build_conversational_continuity_instruction(
        "How does that source support the point?",
        "visitor: What does the doorway mean?\nGuide: The page suggests a framework."
    )
    assert build_conversational_continuity_instruction(
        "Can you elaborate on the previous answer?",
        "Guide: Here is the earlier explanation."
    )


def test_referential_followup_retrieval_uses_prior_visitor_topic_and_doorway_as_hints():
    from contextual_retrieval_subject import build_contextual_retrieval_query

    history = [
        {"role": "user", "content": "What does the Archive say about stewardship and institutional responsibility?"},
        {
            "role": "assistant",
            "content": "The Archive discusses a related framework.",
            "recommendation": {
                "title": "Stewardship and Institutional Responsibility",
                "url": "https://geralddaquila.com/stewardship/",
            },
        },
    ]
    result = build_contextual_retrieval_query(
        "How does that source support the point?",
        history,
    )
    assert result.startswith("How does that source support the point?")
    assert "stewardship and institutional responsibility" in result.casefold()
    assert "Stewardship and Institutional Responsibility" in result
    assert "The Archive discusses a related framework" not in result


def test_retrieval_context_fails_closed_without_prior_topic_or_doorway():
    from contextual_retrieval_subject import build_contextual_retrieval_query

    assert build_contextual_retrieval_query(
        "How does that source support the point?",
        [{"role": "assistant", "content": "A prior explanation with no source identity."}],
    ) == ""


def test_unrelated_question_does_not_inherit_prior_retrieval_topic():
    from contextual_retrieval_subject import build_contextual_retrieval_query

    assert build_contextual_retrieval_query(
        "What is the capital of France?",
        [{"role": "user", "content": "What does the Archive say about stewardship?"}],
    ) == ""


def test_referential_followup_retrieval_preserves_no_doorway_opt_out():
    from contextual_retrieval_subject import build_contextual_retrieval_query

    result = build_contextual_retrieval_query(
        "How does that source support the point? Please don't suggest another page.",
        [{"role": "user", "content": "What does the Archive say about stewardship?"}],
    )
    assert result
    assert "Please don't suggest another page" in result


def test_basic_inquiry_passes_contextual_search_hints_to_canonical_retrieval():
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")
    assert "from contextual_retrieval_subject import build_contextual_retrieval_query" in source
    assert "build_contextual_retrieval_query(query, history)" in source
    assert source.index("build_contextual_retrieval_query(query, history)") < source.index(
        "context_data = use_core.fetch_canonical_context(resource_query)"
    )
    assert "prior_answer_as_evidence=false" in source


def test_contextual_retrieval_augments_instead_of_suppressing_existing_concept_retrieval():
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")
    start = source.index("    _contextual_retrieval_query = build_contextual_retrieval_query(query, history)")
    end = source.index("    # Check the published Glossary", start)
    block = source[start:end]
    assert "not correction_subject" in block
    assert "not source_trace_request" in block
    assert "not concept_subject" not in block
    assert "not discovery_subject" not in block
    assert "_contextual_retrieval_query} | {resource_query" in block
