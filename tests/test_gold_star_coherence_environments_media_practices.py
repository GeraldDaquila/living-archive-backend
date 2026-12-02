import json
import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs" / "qa" / "gold_standard_registry.json"
FIXTURE = ROOT / "tests" / "fixtures" / "general-guide-coherence-environments-media-people-practices-2026-12-02.json"

def test_coherence_response_is_approved_as_standalone_gold_star_only():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    record = next(x for x in registry["records"] if x["benchmark_id"] == fixture["fixture_id"])
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["query"] == fixture["question"]
    assert record["expected_response"] == fixture["response"]
    assert record["provenance"]["screenshot_sha256"] == fixture["screenshot_sha256"] == "bf81ed34d76c2fa291bec06c2e3a896fa09f841c50c8dd9bec5d7d0628021c0b"
    assert record["user_reviewed_response"] is True
    assert record["explicit_user_elevation_approval"] is True
    assert record["runtime_transfer"] is False
    assert record["gold_star_capabilities"]["exact_answer_authority"] is False
    assert record["gold_star_capabilities"]["active_quality_contributor"] is False
    assert record["gold_star_capabilities"]["deterministic_fallback_eligible"] is False
    assert record["numbering_status"] == "UNASSIGNED"
    assert record["expected_doorway"]["url"] == "https://geralddaquila.com/2025/06/10/why-social-media-makes-us-anxious-fomo-comparison-and-mental-health-explained/"
    assert record["doorway_status"] == "VERIFIED_CANONICAL_DESTINATION"
    assert fixture["doorway"]["decision"] == "VERIFIED_CANONICAL_DESTINATION"
    assert record["provenance"]["live_render_verification"]["doorway_verified_permalink"] == record["expected_doorway"]["url"]
    assert "Meaningful Life Around Your Light" in record["doorway_note"]
    assert "Minimalist Life Around Your Light" in record["doorway_note"]
    normalized = re.sub(r"\s+", " ", record["query"]).strip().casefold()
    normalized = re.sub(r"[?.!]+$", "", normalized).strip()
    expected_family = "qf-" + hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]
    assert record["question_family_review"]["family_id"] == expected_family
    assert record["question_family_review"]["classification"] == "NEW_QUESTION_FAMILY"
    approved = [x for x in registry["records"] if x["status"] == "USER_APPROVED_GOLD_STANDARD"]
    quality = [x for x in approved if x.get("gold_star_capabilities", {}).get("generation_class") == "user_approved_response_quality_exemplar"]
    standalone = [x for x in approved if x.get("gold_star_capabilities", {}).get("standalone_response_quality_exemplar") is True]
    audit = registry["integrity_audit"]
    assert registry["audit"] == audit
    assert len(registry["records"]) == audit["registry_record_count"]
    assert len(approved) == audit["approved_gold_star_count"]
    assert len(quality) == audit["approved_response_quality_exemplar_count"]
    assert len(standalone) == audit["standalone_response_quality_exemplar_count"]
    assert audit["active_quality_contributor_count"] == sum(
        item.get("runtime_transfer") is True for item in approved
    )
    assert audit["unassigned_approved_gold_star_count"] == sum(
        item.get("numbering_status") == "UNASSIGNED" for item in approved
    )
    batch = json.loads((ROOT / "docs" / "qa" / "gold_star_registry_batch_audit.json").read_text(encoding="utf-8"))
    assert batch["totals"]["canonical_registry_records"] == len(registry["records"])
    assert batch["totals"]["canonical_approved_gold_standards"] == len(approved)
