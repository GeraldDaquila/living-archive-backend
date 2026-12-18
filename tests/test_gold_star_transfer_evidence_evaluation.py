import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs" / "qa" / "gold_standard_registry.json"
REGISTER = ROOT / "docs" / "qa" / "GOLD_STANDARD_REGISTRY.md"

TRANSFER_ID = "general-guide-gold-star-transfer-evidence-2026-11-29"
CAUSAL_EFFECT_ID = "general-guide-applied-gold-star-causal-effect-2026-11-29"
HELD_CANDIDATE_ID = "general-guide-gold-star-transfer-evidence-evaluation-2026-11-29"


def test_canonical_transfer_and_corrected_causal_effect_records_remain_distinct():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    records = {item["benchmark_id"]: item for item in registry["records"]}
    transfer = records[TRANSFER_ID]
    causal = records[CAUSAL_EFFECT_ID]

    assert transfer["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert causal["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert transfer["query"] != causal["query"]
    assert "additional evidence" in transfer["query"]
    assert "improves response quality" in causal["query"]
    assert "paired effect" in causal["expected_response"]
    assert "same query" in causal["expected_response"]
    assert HELD_CANDIDATE_ID not in records

    for record in (transfer, causal):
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
    approved = [
        item for item in registry["records"]
        if item.get("status") == "USER_APPROVED_GOLD_STANDARD"
    ]
    quality = [
        item for item in approved
        if item.get("gold_star_capabilities", {}).get("generation_class")
        == "user_approved_response_quality_exemplar"
    ]
    standalone = [
        item for item in approved
        if item.get("gold_star_capabilities", {}).get("standalone_response_quality_exemplar") is True
    ]
    unassigned = [
        item for item in approved if item.get("numbering_status") == "UNASSIGNED"
    ]
    assert registry["audit"] == audit
    assert len(registry["records"]) == audit["registry_record_count"]
    assert len(approved) == audit["approved_gold_star_count"]
    assert len(quality) == audit["approved_response_quality_exemplar_count"]
    assert len(standalone) == audit["standalone_response_quality_exemplar_count"]
    assert len(unassigned) == audit["unassigned_approved_gold_star_count"]


def test_documentation_preserves_the_hold_and_requires_original_screenshot_digest():
    doc = REGISTER.read_text(encoding="utf-8")
    assert TRANSFER_ID in doc
    assert CAUSAL_EFFECT_ID in doc
    assert HELD_CANDIDATE_ID in doc
    assert "PR #2273 was held" in doc
    assert "issue #2274 was closed" in doc
    assert "not yet admitted as a second canonical registry record" in doc
    assert "image(20261129-053216).png" in doc
    assert "Do not substitute the later #2283 screenshot" in doc


def test_gold_star_branch_family_runs_consolidated_github_qa():
    workflow = (
        ROOT / ".github" / "workflows" / "github-qa-consolidation.yml"
    ).read_text(encoding="utf-8")

    pull_request_block = workflow.split("  pull_request:\\n", 1)[1].split(
        "  push:\\n", 1
    )[0]
    push_block = workflow.split("  push:\\n", 1)[1].split(
        "\\npermissions:", 1
    )[0]

    # Gold Star changes are validated on pull_request. The push trigger is
    # intentionally main-only so feature branches do not run consolidated QA twice.
    assert "'gold_star_*.py'" in pull_request_block
    assert "'tests/**'" in pull_request_block
    assert "branches:\\n      - main" in push_block
    assert "'goldstar/**'" not in push_block
