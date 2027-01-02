from pathlib import Path


def test_final_visitor_boundary_enforces_floor_after_registered_recovery_and_before_serialization():
    source = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")
    registered_doorway = source.index("apply_registered_query_doorway")
    final_floor = source.index("enforce_final_delivery_floor(query, safe_payload)")
    friendship_recovery = source.index("build_lived_friendship_boundary_recovery", final_floor)
    serialization = source.index("encoded = json.dumps(", final_floor)

    assert registered_doorway < final_floor < friendship_recovery < serialization
    floor_block = source[final_floor:friendship_recovery]
    assert '"baseline_unavailable"' in floor_block
    assert "_outer_status = 503" in floor_block


def test_exact_gold_star_and_deterministic_answers_are_exempt_from_provider_arbitration():
    source = (Path(__file__).resolve().parents[1] / "gold_star_baseline.py").read_text(encoding="utf-8")
    assert 'provenance_class in {' in source
    assert '"llm", "provider", "provider_composition", "llm_composition"' in source
    assert '"gold_star_registry"' in source
    assert '"gold_standard_registry"' in source
    assert '"approved-semantic-reference"' in source
    assert 'if not provider_candidate:' in source
    assert '"not_applicable_non_provider"' in source


def test_unverified_provider_answer_is_replaced_or_withheld_by_validated_independent_floor():
    baseline = (Path(__file__).resolve().parents[1] / "gold_star_baseline.py").read_text(encoding="utf-8")
    main = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")

    assert 'if not has_registered_recovery(question):' in baseline
    assert '"status": "validated"' in baseline
    assert 'return {"payload": result, "state": "baseline_unavailable"}' in baseline
    assert 'return {"payload": result, "state": "baseline_restored_final_delivery"}' in baseline
    final_floor = main.index("enforce_final_delivery_floor(query, safe_payload)")
    serialization = main.index("encoded = json.dumps(", final_floor)
    block = main[final_floor:serialization]
    assert '"baseline_restored_final_delivery"' in block
    assert '"baseline_unavailable"' in block
    assert "_outer_status = 503" in block


def test_policy_docs_distinguish_gold_star_count_from_visitor_quality():
    policy = (Path(__file__).resolve().parents[1] / "docs" / "visitor-quality-floor-arbitration.md").read_text(encoding="utf-8")
    assert "Gold Star counts are inventory metadata, not a satisfaction metric" in policy
    assert "paired responses" in policy


def test_canonical_and_deterministic_responses_are_not_misclassified_as_llm_candidates():
    source = (Path(__file__).resolve().parents[1] / "gold_star_baseline.py").read_text(encoding="utf-8")
    provider_class = source[source.index("provider_candidate = ("):source.index("if not provider_candidate:")]
    assert 'if provenance_class in {' in provider_class
    assert '"deterministic_recovery"' in provider_class
    assert '"gold_star_registry"' in provider_class
    assert '"gold_standard_registry"' in provider_class
    assert '"visitor_quality_floor_arbitration"' in provider_class
    assert '"gold_star_provider_independent_baseline"' in provider_class
    assert '"deterministic-contract-recovery"' in provider_class
    assert '"approved-reference"' in provider_class
    assert '"approved-semantic-reference"' in provider_class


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
