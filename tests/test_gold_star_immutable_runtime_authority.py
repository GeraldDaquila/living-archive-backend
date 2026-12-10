import json

import general_guide_gold_standards as gold


def test_canonical_approved_gold_star_is_served_without_legacy_runtime_flag(tmp_path, monkeypatch):
    """Gold Star approval cannot silently lose exact-query authority to a second flag."""
    query = "A previously approved Gold Star question?"
    answer = "The frozen canonical answer must be served verbatim."
    record = {
        "benchmark_id": "test-immutable-gold-star-authority",
        "status": "USER_APPROVED_GOLD_STANDARD",
        "query": query,
        "expected_response": answer,
        "gold_star_capabilities": {
            "exact_answer_authority": True,
            "active_quality_contributor": True,
            "deterministic_fallback_eligible": True,
        },
        # Intentionally omit runtime_exact_query_authority.
        "expected_doorway": None,
        "doorway_status": "INTENTIONALLY_NONE_APPROVED",
        "assertions": [],
    }
    legacy_path = tmp_path / "legacy.json"
    canonical_path = tmp_path / "canonical.json"
    legacy_path.write_text(json.dumps({"records": [], "exact_query_release_candidates": []}), encoding="utf-8")
    canonical_path.write_text(json.dumps({"records": [record]}), encoding="utf-8")
    monkeypatch.setattr(gold, "_REGISTRY_PATH", legacy_path)
    monkeypatch.setattr(gold, "_CANONICAL_GOLD_STAR_REGISTRY_PATH", canonical_path)

    resolved = gold.resolve_exact_gold_standard(query)

    assert resolved is not None
    assert resolved["expected_response"] == answer
    assert resolved["benchmark_id"] == record["benchmark_id"]


def test_exact_gold_star_answer_is_not_rewritten_by_normalization():
    """Punctuation/spacing normalization resolves authority; it never edits answer text."""
    query = "An approved canonical question?"
    answer = "Canonical answer: preserve exact wording, punctuation, and paragraphs."
    record = {
        "benchmark_id": "test-answer-freeze",
        "status": "USER_APPROVED_GOLD_STANDARD",
        "query": query,
        "expected_response": answer,
        "gold_star_capabilities": {"exact_answer_authority": True},
        "expected_doorway": None,
        "doorway_status": "INTENTIONALLY_NONE_APPROVED",
        "assertions": [],
    }
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as directory:
        legacy = Path(directory) / "legacy.json"
        canonical = Path(directory) / "canonical.json"
        legacy.write_text(json.dumps({"records": [], "exact_query_release_candidates": []}), encoding="utf-8")
        canonical.write_text(json.dumps({"records": [record]}), encoding="utf-8")
        original_legacy = gold._REGISTRY_PATH
        original_canonical = gold._CANONICAL_GOLD_STAR_REGISTRY_PATH
        gold._REGISTRY_PATH = legacy
        gold._CANONICAL_GOLD_STAR_REGISTRY_PATH = canonical
        try:
            resolved = gold.resolve_exact_gold_standard("  AN APPROVED CANONICAL QUESTION!!! ")
            assert resolved["expected_response"] == answer
        finally:
            gold._REGISTRY_PATH = original_legacy
            gold._CANONICAL_GOLD_STAR_REGISTRY_PATH = original_canonical
