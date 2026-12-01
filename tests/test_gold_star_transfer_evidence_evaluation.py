import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs" / "qa" / "gold_standard_registry.json"
REGISTER = ROOT / "docs" / "qa" / "GOLD_STANDARD_REGISTRY.md"

FIRST_ID = "general-guide-applied-gold-star-causal-effect-2026-11-29"
SECOND_ID = "general-guide-gold-star-transfer-evidence-evaluation-2026-11-29"
FAMILY_ID = "qf-0b4687b1028e8d4d"


def test_two_approved_causal_effect_formulations_are_preserved_in_one_family():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    records = {item["benchmark_id"]: item for item in registry["records"]}
    first = records[FIRST_ID]
    second = records[SECOND_ID]

    assert first["status"] == second["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert first["query"] == second["query"]
    assert first["expected_response"] != second["expected_response"]
    assert first["question_family_review"]["family_id"] == FAMILY_ID
    assert second["question_family_review"]["family_id"] == FAMILY_ID
    assert first["question_family_review"]["related_benchmark_ids"] == [SECOND_ID]
    assert second["question_family_review"]["classification"] == "STANDALONE_RESPONSE_QUALITY_EXEMPLAR"
    assert second["question_family_review"]["related_benchmark_ids"] == [FIRST_ID]

    for record in (first, second):
        capabilities = record["gold_star_capabilities"]
        assert record["user_reviewed_response"] is True
        assert record["explicit_user_elevation_approval"] is True
        assert record["expected_doorway"] is None
        assert record["numbering_status"] == "UNASSIGNED"
        assert record["runtime_transfer"] is False
        assert capabilities["generation_class"] == "user_approved_response_quality_exemplar"
        assert capabilities["standalone_response_quality_exemplar"] is True
        assert capabilities["exact_answer_authority"] is False
        assert capabilities["active_quality_contributor"] is False
        assert capabilities["deterministic_fallback_eligible"] is False

    audit = registry["integrity_audit"]
    assert len(registry["records"]) == audit["registry_record_count"] == 246
    assert audit["approved_gold_star_count"] == 205
    assert audit["approved_response_quality_exemplar_count"] == 64
    assert audit["standalone_response_quality_exemplar_count"] == 63
    assert audit["unassigned_approved_gold_star_count"] == 166


def test_transfer_evidence_documentation_covers_all_approved_formulations():
    doc = REGISTER.read_text(encoding="utf-8")
    for benchmark_id in (
        "general-guide-gold-star-transfer-evidence-2026-11-29",
        FIRST_ID,
        SECOND_ID,
    ):
        assert benchmark_id in doc
    assert FAMILY_ID in doc
    assert "two separately approved formulations" in doc


def test_gold_star_branch_family_runs_consolidated_github_qa():
    workflow = (
        ROOT / ".github" / "workflows" / "github-qa-consolidation.yml"
    ).read_text(encoding="utf-8")
    assert "'goldstar/**'" in workflow
