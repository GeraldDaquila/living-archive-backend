import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = ROOT / "docs" / "qa" / "gold_standard_registry.json"
FIXTURE_PATH = ROOT / "tests" / "fixtures" / "general-guide-measurement-improve-damage-system-gold-star-2026-12-06.json"


def test_reviewed_measurement_response_is_frozen_verbatim():
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    matches = [item for item in registry["records"] if item["benchmark_id"] == fixture["benchmark_id"]]
    assert len(matches) == 1
    record = matches[0]
    assert record == fixture
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["query"] == "How can measurement improve a system, and how can it damage one?"
    assert record["user_reviewed_response"] is True
    assert record["explicit_user_elevation_approval"] is True
    assert record["freeze_policy"] == "immutable_user_approved_gold_standard"
    assert "Goodhart’s Law" in record["expected_response"]
    assert "appearance of health rather than for genuine resilience or progress" in record["expected_response"]
    assert record["expected_response"].startswith("Measurement improves a system when it clarifies what matters")


def test_live_screenshot_provenance_and_wordpress_doorway_are_exact():
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    provenance = fixture["provenance"]
    live = provenance["live_render_verification"]
    assert provenance["screenshot_sha256"] == "486218d214344136c28aee6f2d93bdfde4b773bd5d2d5c49ea123ddc144db620"
    assert live["visitor_question"] == fixture["query"]
    assert live["continuation_card_heading"] == "CONTINUE EXPLORING"
    assert live["continuation_card_body"] == "This resource offers a related perspective on the question you have raised, and a useful next step if you would like to explore the topic further in the Living Archive."
    assert live["doorway_title"] == fixture["expected_doorway"]["title"]
    assert live["doorway_url"] == "https://geralddaquila.com/2026/04/04/incentives-drive-behavior-why-good-intentions-fail-in-systems/"
    assert live["doorway_verified_permalink"] == live["doorway_url"]
    assert live["status"] == "USER_SUPPLIED_PRE_ADMISSION_LIVE_VISITOR_SCREENSHOT_REVIEWED"
    assert live["wordpress_post_id"] == 44296
    assert live["wordpress_status"] == "publish"
    assert fixture["doorway_status"] == "VERIFIED_CANONICAL_DESTINATION"


def test_exemplar_is_standalone_without_runtime_exact_answer_fallback_or_serial_authority():
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    capabilities = fixture["gold_star_capabilities"]
    assert fixture["runtime_transfer"] is False
    assert capabilities["generation_class"] == "user_approved_response_quality_exemplar"
    assert capabilities["standalone_response_quality_exemplar"] is True
    assert capabilities["exact_answer_authority"] is False
    assert capabilities["active_quality_contributor"] is False
    assert capabilities["deterministic_fallback_eligible"] is False
    assert fixture["numbering_status"] == "UNASSIGNED"
    assert fixture["numbering_unassigned_reason_code"] == "NO_SERIAL_ALLOCATION_REQUESTED"
    assert "gold_star_number" not in fixture


def test_question_family_identity_matches_normalized_exact_question():
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    normalized = re.sub(r"\s+", " ", fixture["query"]).strip().casefold()
    normalized = re.sub(r"[?.!]+$", "", normalized).strip()
    expected = "qf-" + hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]
    review = fixture["question_family_review"]
    assert review["family_id"] == expected == "qf-17e04d7e7db91ce0"
    assert review["classification"] == "NEW_QUESTION_FAMILY"
    assert review["related_benchmark_ids"] == []


# Registry counts are intentionally derived from the canonical records to prevent drift.

def test_registry_inventory_and_audit_reconcile_after_admission():
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    approved = [item for item in registry["records"] if item.get("status") == "USER_APPROVED_GOLD_STANDARD"]
    active = [item for item in approved if item.get("runtime_transfer") is True]
    quality = [item for item in approved if item.get("gold_star_capabilities", {}).get("generation_class") == "user_approved_response_quality_exemplar"]
    standalone = [item for item in approved if item.get("gold_star_capabilities", {}).get("standalone_response_quality_exemplar") is True]
    audit = registry["integrity_audit"]
    assert audit == registry["audit"]
    assert audit["registry_record_count"] == len(registry["records"])
    assert audit["approved_gold_star_count"] == len(approved)
    assert audit["active_quality_contributor_count"] == len(active) == 140
    assert audit["approved_response_quality_exemplar_count"] == len(quality)
    assert audit["standalone_response_quality_exemplar_count"] == len(standalone)
    assert audit["numbered_gold_star_record_count"] == len(numbered)
    assert audit["unassigned_approved_gold_star_count"] == len([r for r in approved if r.get("numbering_status") == "UNASSIGNED"])


def test_four_lens_diagnosis_v3_is_user_approved_standalone_gold_star():
    fixture = json.loads((ROOT / "tests" / "fixtures" / "general-guide-four-lens-diagnosis-successor-review-2026-12-07.json").read_text(encoding="utf-8"))
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    candidate = fixture["successor"]
    matches = [item for item in registry["records"] if item["benchmark_id"] == candidate["benchmark_id"]]
    assert len(matches) == 1
    record = matches[0]
    assert candidate["status"] == record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["query"] == fixture["question"]
    assert record["expected_response"] == candidate["expected_response"]
    assert record["provenance"]["screenshot_filename"] == "image(9).webp"
    assert record["provenance"]["screenshot_sha256"] == "8a8b5648d7ee2c9fa3836b7fc6307656e5535e26b649f84550326ef9a8b4d2ed"
    assert record["explicit_user_elevation_approval"] is True
    assert record["gold_star_capabilities"]["standalone_response_quality_exemplar"] is True
    assert record["runtime_transfer"] is False
    assert record["gold_star_capabilities"]["exact_answer_authority"] is False
    assert record["gold_star_capabilities"]["active_quality_contributor"] is False
    assert record["gold_star_capabilities"]["deterministic_fallback_eligible"] is False
    assert record["numbering_status"] == "UNASSIGNED"
    assert record["expected_doorway"] is None
    assert record["observed_doorway_title"] == "When Systems Are Stronger Than Leaders"
    assert record["doorway_status"] == "OBSERVED_UNVERIFIED_NOT_APPROVED"
