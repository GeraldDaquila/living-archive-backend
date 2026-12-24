"""Regression guard for the non-negotiable Gold Star floor / LLM ceiling invariant."""

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_gold_star_integrity_gate_declares_its_limited_role_and_primary_invariant():
    source = (ROOT / "gold_star_response_floor.py").read_text(encoding="utf-8")
    assert 'ARCHITECTURAL_INVARIANT = "GOLD_STAR_FLOOR_LLM_CEILING"' in source
    assert 'QUALITY_ROLE = "integrity_gate_not_substantive_baseline"' in source
    assert "NOT the Gold Star quality baseline" in source
    assert "provider-independent Gold Star baseline" in source


def test_main_runtime_boot_guard_names_the_non_negotiable_quality_rule():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    assert "NON-NEGOTIABLE USE QUALITY INVARIANT: GOLD STAR IS THE FLOOR; LLMs ARE THE CEILING." in source
    assert '!= "GOLD_STAR_FLOOR_LLM_CEILING"' in source
    assert "Gold Star = mandatory provider-independent substantive floor; LLM = optional enrichment ceiling." in source


def test_contract_document_forbids_treating_retrieval_or_provider_selection_as_application():
    source = (ROOT / "docs" / "GOLD_STAR_QUALITY_INVARIANT.md").read_text(encoding="utf-8")
    assert "Candidate retrieval, prompt exposure, provider-reported selection" in source
    assert "documentation or telemetry alone does not satisfy acceptance" in source.lower()
    assert "Provider timeout, exhaustion, rejection" in source


def test_runtime_contract_does_not_claim_integrity_gate_is_the_substantive_baseline():
    source = (ROOT / "gold_star_response_floor.py").read_text(encoding="utf-8")
    assert "It is NOT, by itself, the substantive" in source
    assert "does NOT prove that" in source
