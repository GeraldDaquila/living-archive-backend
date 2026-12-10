import json
import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs" / "qa" / "gold_star_registry.json"
FIXTURE = ROOT / "tests" / "fixtures" / "general-guide-constitutional-reasoning-institutional-resilience-gold-star-2026-12-08.json"
BENCHMARK_ID = "general-guide-constitutional-reasoning-institutional-resilience-2026-12-08"
QUERY = "What does constitutional reasoning contribute to institutional resilience?"
DOORWAY = "https://geralddaquila.com/institutional-cornerstones-2/"


def normalize(value):
    text = str(value or "").translate(str.maketrans({
        "‐": "-", "‑": "-", "‒": "-", "–": "-", "—": "-", "−": "-",
        "‘": "'", "’": "'", "ʼ": "'", "＇": "'",
    }))
    return re.sub(r"[?.!]+$", "", re.sub(r"\\s+", " ", text).strip().casefold()).strip()


def test_constitutional_resilience_gold_star_registry_fixture_parity():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    record = next(item for item in registry["records"] if item["benchmark_id"] == BENCHMARK_ID)
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["query"] == fixture["question"] == QUERY
    assert record["expected_response"] == fixture["response"]
    assert record["expected_doorway"]["url"] == fixture["doorway"]["url"] == DOORWAY
    assert record["expected_doorway"]["title"] == fixture["doorway"]["title"] == "Institutional Cornerstones"
    assert record["provenance"]["screenshot_sha256"] == fixture["screenshot_sha256"]
    assert record["user_reviewed_response"] is True
    assert record["explicit_user_elevation_approval"] is True


def test_constitutional_resilience_exemplar_is_bounded_and_non_runtime():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    record = next(item for item in registry["records"] if item["benchmark_id"] == BENCHMARK_ID)
    capabilities = record["gold_star_capabilities"]
    assert record["runtime_transfer"] is False
    assert capabilities["standalone_response_quality_exemplar"] is True
    assert capabilities["exact_answer_authority"] is False
    assert capabilities["active_quality_contributor"] is False
    assert capabilities["deterministic_fallback_eligible"] is False
    assert record["numbering_status"] == "UNASSIGNED"
    assert record["question_family_review"]["classification"] == "NEW_QUESTION_FAMILY"
    normalized = normalize(QUERY)
    family_id = "qf-" + hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]
    assert record["question_family_review"]["family_id"] == family_id
    approved_same_query = [
        item for item in registry["records"]
        if item.get("status") == "USER_APPROVED_GOLD_STANDARD"
        and normalize(item.get("query")) == normalized
    ]
    assert len(approved_same_query) >= 1
    assert all(
        item.get("gold_star_capabilities", {}).get("exact_answer_authority") is False
        and item.get("gold_star_capabilities", {}).get("active_quality_contributor") is False
        and item.get("gold_star_capabilities", {}).get("deterministic_fallback_eligible") is False
        for item in approved_same_query
    ), "same-query approved records must remain response-quality exemplars, not runtime answer authorities"
    assert record["question_family_review"]["related_benchmark_ids"] == []


def test_constitutional_resilience_answer_contains_five_distinct_mechanisms_and_synthesis():
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    response = fixture["response"]
    for mechanism in (
        "Stability through shared expectations",
        "Conflict-resolution mechanisms",
        "Adaptability with safeguards",
        "Legitimacy and trust infrastructure",
        "Governance architecture",
    ):
        assert mechanism in response
    assert "structural scaffolding" in response
    assert "shocks, change, or internal conflict" in response


def test_canonical_doorway_is_verified_current_page_not_superseded_slug():
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    doorway = fixture["doorway"]
    assert doorway["wordpress_page_id"] == 75221
    assert doorway["status"] == "publish"
    assert doorway["url"] == DOORWAY
    assert "/institutional-cornerstones/" not in doorway["url"]
