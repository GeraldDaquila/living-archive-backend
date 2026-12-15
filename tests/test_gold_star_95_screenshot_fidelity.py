"""Protect Gold Star #95's screenshot-approved response from registry drift.

The visitor screenshot is the approval source. This fixture is intentionally
verbatim and is not a prompt template or authority for other question families.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs/qa/gold_standard_registry.json"
BENCHMARK_ID = (
    "general-guide-autonomy-dependence-mature-interdependence-gold-star-2026-12-15"
)
APPROVED_QUERY = (
    "What is the relationship between autonomy, dependence, and mature interdependence?"
)
SCREENSHOT_APPROVED_RESPONSE = """Autonomy refers to the capacity of an individual or system to act independently, make its own decisions, and regulate its behavior without external control. Dependence, in contrast, describes a state in which one relies on another for resources, guidance, or support, limiting self-direction. Mature interdependence integrates these two poles: it is a relational stance where parties retain their autonomy while consciously choosing to rely on each other for complementary strengths. In such a partnership, dependence is not a loss of self-governance but a voluntary, balanced sharing of responsibilities that enhances overall effectiveness.

The relationship can be visualized as a dynamic triangle. Autonomy occupies one vertex, representing self-sufficiency; dependence occupies the opposite vertex, representing reliance. The third vertex—mature interdependence—connects the two by redefining dependence as a strategic, reciprocal exchange rather than a deficit.

When each participant respects the other's autonomy, the interdependent link becomes resilient: it allows flexibility, mutual growth, and shared purpose without eroding individual agency. Thus, autonomy and dependence are not mutually exclusive; mature interdependence harmonizes them into a collaborative mode that leverages both independence and mutual support"""
EXPECTED_SHA256 = "f084754548e9d1809b7656ba0fabac8e3f25d71a0e564faefb5acdd0d861b73f"


def gold_star_95() -> dict:
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    matches = [
        record for record in registry["records"]
        if record.get("benchmark_id") == BENCHMARK_ID
    ]
    assert len(matches) == 1, "Gold Star #95 must have one canonical registry record"
    return matches[0]


def test_gold_star_95_expected_response_matches_owner_approved_screenshot_verbatim():
    record = gold_star_95()
    response = record["expected_response"]
    assert record["query"] == APPROVED_QUERY
    assert response == SCREENSHOT_APPROVED_RESPONSE
    assert hashlib.sha256(response.encode("utf-8")).hexdigest() == EXPECTED_SHA256


def test_gold_star_95_does_not_gain_runtime_authority_by_response_freeze():
    record = gold_star_95()
    capabilities = record["gold_star_capabilities"]
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["gold_star_number"] == 95
    assert capabilities["exact_answer_authority"] is True\n    assert capabilities["exact_question_only_serving"] is True
    assert capabilities["active_quality_contributor"] is False
    assert capabilities["deterministic_fallback_eligible"] is False
    assert record["runtime_transfer"] is False


def test_gold_star_95_unverified_doorway_is_not_promoted_to_canonical_url():
    record = gold_star_95()
    assert record["expected_doorway"] is None
    assert record["doorway_status"] == "OBSERVED_UNVERIFIED_NOT_APPROVED"
    assert record["observed_doorway_title"] == "Sovereignty Without Isolation"


def test_gold_star_95_exact_query_resolves_approved_response_verbatim_only():
    from general_guide_gold_standards import resolve_exact_gold_standard

    record = gold_star_95()
    resolved = resolve_exact_gold_standard(APPROVED_QUERY)
    assert resolved is not None
    assert resolved["benchmark_id"] == BENCHMARK_ID
    assert resolved["expected_response"] == SCREENSHOT_APPROVED_RESPONSE
    assert resolved["expected_response"] == record["expected_response"]
    assert resolve_exact_gold_standard(
        "Can you explain how autonomy and reliance relate to healthy cooperation?"
    ) is None
