from pathlib import Path


def test_final_visitor_boundary_enforces_floor_after_all_answer_mutations():
    source = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")
    floor = source.index("visitor_quality_floor_arbitration")
    terminal_floor = source.index("apply_response_floor_boundary", floor)
    serialization = source.index("encoded = json.dumps(", terminal_floor)
    assert floor < terminal_floor < serialization
    assert "improvement_evidence=None" in source[floor:terminal_floor]
    assert "llm_candidate_admitted" in source[floor:terminal_floor]


def test_exact_gold_star_answer_is_exempt_from_provider_arbitration():
    source = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")
    arbitration = source.index("_provider_candidate_present = bool(")
    exact_authority = source.rindex("_terminal_exact_standard = (", 0, arbitration)
    block = source[arbitration:source.index("from gold_star_response_floor import apply_response_floor_boundary", arbitration)]
    assert "_terminal_exact_standard is None" in block
    assert "_final_exact_gold_standard_authority(query)" in source[exact_authority:arbitration]


def test_unverified_provider_answer_is_replaced_by_deterministic_floor():
    source = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")
    start = source.index("_provider_candidate_present = bool(")
    end = source.index("from gold_star_response_floor import apply_response_floor_boundary", start)
    block = source[start:end]
    assert "_build_quality_floor(query)" in block
    assert '_validated_floor.get("status") == "validated"' in block
    assert "feedback_loop_distinction_recovery(query)" in block
    assert "improvement_evidence=None" in block
    assert 'safe_payload["response"] = _deterministic_floor' in block
    assert "visitor_quality_floor_unavailable" in block
    assert "_outer_status = 503" in block


def test_policy_docs_distinguish_gold_star_count_from_visitor_quality():
    policy = (Path(__file__).resolve().parents[1] / "docs" / "visitor-quality-floor-arbitration.md").read_text(encoding="utf-8")
    assert "Gold Star counts are inventory metadata, not a satisfaction metric" in policy
    assert "paired responses" in policy


def test_canonical_and_deterministic_responses_are_not_misclassified_as_llm_candidates():
    source = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")
    start = source.index("_provider_candidate_present = bool(")
    end = source.index("from gold_star_response_floor import apply_response_floor_boundary", start)
    block = source[start:end]
    assert "deterministic-contract-recovery" in block
    assert "approved-reference" in block
    assert "approved-semantic-reference" in block
    assert "gold_standard_registry" in block


def test_semantic_gold_star_match_is_immutable_through_terminal_floor_and_continuation():
    source = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")
    start = source.index("_terminal_semantic_gold_match = safe_payload.get")
    floor_import = source.index("from gold_star_response_floor import apply_response_floor_boundary", start)
    authority_block = source[start:floor_import]
    floor_call_end = source.index("safe_payload, _outer_status = apply_response_floor_boundary(", floor_import)
    floor_call = source[floor_call_end:source.index(")", floor_call_end) + 1]
    assert "_terminal_semantic_gold_valid" in authority_block
    assert "USER_APPROVED_GOLD_STAR_EXACT_ANSWER_AUTHORITY" in authority_block
    assert "verbatim_required" in authority_block
    assert "semantic_similarity_is_not_authority" in authority_block
    assert "exact_standard=(" in floor_call
    assert "_terminal_semantic_gold_valid" in floor_call
    assert "_terminal_semantic_gold_response" in source
