import hashlib
import json
import re
from pathlib import Path

from general_guide_gold_standards import resolve_exact_gold_standard

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = ROOT / "docs" / "qa" / "gold_standard_registry.json"
FIXTURE_PATH = ROOT / "tests" / "fixtures" / "general-guide-stewardship-paternalism-safeguards-2026-12-03.json"


def test_original_paternalism_answer_is_exact_release_candidate_authority_for_one_question():
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    resolved = resolve_exact_gold_standard(fixture["query"])
    assert resolved is not None
    assert resolved["benchmark_id"] == fixture["benchmark_id"]
    assert resolved["expected_response"] == fixture["expected_response"]
    assert resolved["doorway_title"] == fixture["expected_doorway"]["title"]
    assert resolved["doorway_url"] == fixture["expected_doorway"]["url"]
    assert resolved["doorway_rationale"] == fixture["expected_doorway"]["rationale"]


def test_exact_authority_is_not_extended_to_paraphrases_or_adjacent_questions():
    assert resolve_exact_gold_standard("Can stewardship become paternalistic? What safeguards are needed?") is not None
    assert resolve_exact_gold_standard("How can stewardship avoid paternalism?") is None
    assert resolve_exact_gold_standard("What safeguards prevent paternalistic leadership?") is None


def test_exact_authority_keeps_original_answer_verbatim_and_doorway_independent():
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    resolved = resolve_exact_gold_standard(fixture["query"])
    assert resolved["expected_response"] == fixture["expected_response"]
    assert "Decision-making without representation" in resolved["expected_response"]
    assert "Capacity-building for stakeholders" in resolved["expected_response"]
    assert resolved["doorway_title"] == "What Is Overflow? Reframing Abundance Beyond Wealth Accumulation"
    assert resolved["doorway_url"] == "https://geralddaquila.com/2026/05/31/what-is-overflow-reframing-abundance-beyond-wealth-accumulation/"


def test_question_family_identity_matches_normalized_exact_question():
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    normalized = re.sub(r"\s+", " ", fixture["query"]).strip().casefold()
    normalized = re.sub(r"[?.!]+$", "", normalized).strip()
    expected = "qf-" + hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]
    assert fixture["question_family_review"]["family_id"] == expected


def test_standalone_authority_does_not_grant_runtime_learning_or_fallback():
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    caps = fixture["gold_star_capabilities"]
    assert caps["exact_answer_authority"] is True
    assert caps["standalone_response_quality_exemplar"] is False
    assert caps["active_quality_contributor"] is False
    assert caps["deterministic_fallback_eligible"] is False
    assert fixture["runtime_transfer"] is False
    assert fixture["numbering_status"] == "NOT_APPLICABLE_RELEASE_CANDIDATE"


def test_registry_inventory_and_release_candidate_state_reconcile():
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    approved = [x for x in registry["records"] if x.get("status") == "USER_APPROVED_GOLD_STANDARD"]
    candidate = next(x for x in registry["exact_query_release_candidates"] if x["benchmark_id"] == "general-guide-stewardship-paternalism-safeguards-2026-12-03")
    active = [x for x in approved if x.get("runtime_transfer") is True]
    quality = [x for x in approved if x.get("gold_star_capabilities", {}).get("generation_class") == "user_approved_response_quality_exemplar"]
    standalone = [x for x in approved if x.get("gold_star_capabilities", {}).get("standalone_response_quality_exemplar") is True]
    audit = registry["integrity_audit"]
    assert candidate["status"] == "USER_APPROVED_RELEASE_CANDIDATE"
    assert candidate["gold_star_capabilities"]["exact_answer_authority"] is True
    assert candidate["provenance"]["post_release_live_review"] == "PENDING"
    assert audit == registry["audit"]
    assert audit["registry_record_count"] == len(registry["records"]) == 265
    assert audit["approved_gold_star_count"] == len(approved) == 224
    assert audit["active_quality_contributor_count"] == len(active) == 140
    assert audit["approved_response_quality_exemplar_count"] == len(quality) == 83
    assert audit["standalone_response_quality_exemplar_count"] == len(standalone) == 81
    assert audit["numbered_gold_star_record_count"] == 39
    assert audit["unassigned_approved_gold_star_count"] == 185
