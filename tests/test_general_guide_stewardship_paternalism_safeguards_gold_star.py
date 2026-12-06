import json
from pathlib import Path

from general_guide_gold_standards import resolve_exact_gold_standard

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = ROOT / "docs" / "qa" / "gold_standard_registry.json"
FIXTURE_PATH = ROOT / "tests" / "fixtures" / "general-guide-stewardship-paternalism-safeguards-2026-12-03.json"


def test_paternalism_answer_is_an_approved_frozen_gold_star_exemplar():
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    record = next(x for x in registry["records"] if x["benchmark_id"] == fixture["benchmark_id"])
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["expected_response"] == fixture["expected_response"]
    assert record["expected_doorway"] == fixture["expected_doorway"]
    assert record["freeze_policy"] == "immutable_user_approved_gold_standard"


def test_exact_question_serves_frozen_answer_and_corrected_doorway():
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    resolved = resolve_exact_gold_standard(fixture["query"])
    assert resolved is not None
    assert resolved["benchmark_id"] == fixture["benchmark_id"]
    assert resolved["expected_response"] == fixture["expected_response"]
    assert resolved["doorway_title"] == fixture["expected_doorway"]["title"]
    assert resolved["doorway_url"] == fixture["expected_doorway"]["url"]
    assert resolved["doorway_rationale"] == fixture["expected_doorway"]["rationale"]


def test_terminal_exact_gold_star_restoration_synchronizes_all_public_doorway_aliases():
    import main

    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    frozen_response = fixture["expected_response"]
    restored = main._guide_restore_verified_doorway(
        {"response": frozen_response, "answer": frozen_response},
        fixture["query"],
    )
    expected = fixture["expected_doorway"]

    assert restored["response"] == frozen_response
    assert restored["answer"] == frozen_response
    assert restored["recommendation"]["title"] == expected["title"]
    assert restored["recommendation"]["url"] == expected["url"]
    assert restored["canonical_doorway"] == restored["recommendation"]
    assert restored["authoritative_doorway"] == restored["recommendation"]
    assert restored["doorway_title"] == expected["title"]
    assert restored["doorway_url"] == expected["url"]
    assert restored["doorway_rationale"] == expected["rationale"]
    assert restored["doorway_selection_source"] == "approved_exact_gold_standard"


def test_exact_answer_authority_is_bounded_to_the_exact_question():
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    assert resolve_exact_gold_standard(fixture["query"]) is not None
    assert resolve_exact_gold_standard("How can stewardship avoid paternalism?") is None
    assert resolve_exact_gold_standard("What safeguards prevent paternalistic leadership?") is None


def test_frozen_answer_and_corrected_doorway_are_preserved_verbatim():
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    assert "Decision-making without representation" in fixture["expected_response"]
    assert "Capacity-building for stakeholders" in fixture["expected_response"]
    assert fixture["expected_doorway"]["title"] == "What Is Overflow? Reframing Abundance Beyond Wealth Accumulation"
    assert fixture["expected_doorway"]["url"] == "https://geralddaquila.com/2026/05/31/what-is-overflow-reframing-abundance-beyond-wealth-accumulation/"


def test_standalone_gold_star_has_exact_question_only_authority_without_transfer_or_fallback():
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    caps = fixture["gold_star_capabilities"]
    assert caps["exact_answer_authority"] is True
    assert caps["exact_question_only_serving"] is True
    assert caps["standalone_response_quality_exemplar"] is True
    assert caps["active_quality_contributor"] is False
    assert caps["deterministic_fallback_eligible"] is False
    assert fixture["runtime_transfer"] is False
    assert fixture["numbering_status"] == "UNASSIGNED"


def test_registry_inventory_and_post_correction_live_review_reconcile():
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    record = next(x for x in registry["records"] if x["benchmark_id"] == "general-guide-stewardship-paternalism-safeguards-2026-12-03")
    approved = [x for x in registry["records"] if x.get("status") == "USER_APPROVED_GOLD_STANDARD"]
    active = [x for x in approved if x.get("runtime_transfer") is True]
    quality = [x for x in approved if x.get("gold_star_capabilities", {}).get("generation_class") == "user_approved_response_quality_exemplar"]
    standalone = [x for x in approved if x.get("gold_star_capabilities", {}).get("standalone_response_quality_exemplar") is True]
    audit = registry["integrity_audit"]
    assert record["provenance"]["post_release_live_review"]["status"] == "USER_SUPPLIED_POST_CORRECTION_LIVE_VISITOR_SCREENSHOT_REVIEWED"
    assert record["provenance"]["post_release_live_review"]["doorway_url"] == record["expected_doorway"]["url"]
    assert audit == registry["audit"]
    assert audit["registry_record_count"] == len(registry["records"])
    assert audit["approved_gold_star_count"] == len(approved)
    assert audit["active_quality_contributor_count"] == len(active)
    assert audit["approved_response_quality_exemplar_count"] == len(quality)
    assert audit["standalone_response_quality_exemplar_count"] == len(standalone)
    assert audit["numbered_gold_star_record_count"] == sum(x.get("numbering_status") == "ASSIGNED" for x in approved)
    assert audit["unassigned_approved_gold_star_count"] == sum(x.get("numbering_status") == "UNASSIGNED" for x in approved)



def test_third_post_correction_visitor_screenshot_is_preserved_as_evidence():
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    record = next(x for x in registry["records"] if x["benchmark_id"] == "general-guide-stewardship-paternalism-safeguards-2026-12-03")
    reviews = record["provenance"]["additional_post_release_live_reviews"]
    review = next(x for x in reviews if x["screenshot_filename"] == "image(10).webp")
    assert review["status"] == "USER_SUPPLIED_THIRD_POST_CORRECTION_LIVE_VISITOR_SCREENSHOT_REVIEWED"
    assert review["screenshot_sha256"] == "f1856e2e0cc4e1037019d73cc60a24cc0d192ecd3705b95c63dc25cc3f467787"
    assert review["doorway_url"] == record["expected_doorway"]["url"]
    assert "four structural dynamics" in review["response_assessment"]
    assert "seven safeguards" in review["response_assessment"]



def test_second_post_correction_visitor_screenshot_is_preserved_as_evidence():
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    record = next(x for x in registry["records"] if x["benchmark_id"] == "general-guide-stewardship-paternalism-safeguards-2026-12-03")
    reviews = record["provenance"]["additional_post_release_live_reviews"]
    review = next(x for x in reviews if x["screenshot_filename"] == "image(9).webp")
    assert review["status"] == "USER_SUPPLIED_SECOND_POST_CORRECTION_LIVE_VISITOR_SCREENSHOT_REVIEWED"
    assert review["screenshot_sha256"] == "ddcd0fafd60bac346f977cb42da13cc9abe86060622e3d6ec966f9d3432974d4"
    assert review["doorway_url"] == record["expected_doorway"]["url"]
    assert "four structural dynamics" in review["response_assessment"]
    assert "seven safeguards" in review["response_assessment"]
