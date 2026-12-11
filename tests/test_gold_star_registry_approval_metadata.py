import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = ROOT / "docs" / "qa" / "gold_star_registry.json"
BENCHMARK_ID = (
    "general-guide-philippines-parenting-risk-hope-family-choice-gold-star-2026-12-08"
)


def test_parenting_gold_star_record_has_normalized_approval_evidence_without_authority_expansion():
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    records = [
        record for record in registry["records"]
        if record.get("benchmark_id") == BENCHMARK_ID
    ]
    assert len(records) == 1
    record = records[0]

    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["explicit_user_elevation_approval"] is True
    assert record["user_approved_at"] == "2026-12-08"
    assert record["elevation_approval_evidence"] == (
        "User explicitly instructed “elevate to gold star” after supplying "
        "the complete exact Guide response text and its visible Continue "
        "Exploring link in this conversation on 2026-12-08."
    )

    assert record["query"] == (
        "Why would someone choose to raise children in the Philippines when "
        "there are many societal problems (poverty, low-trust, high-power "
        "distance), as well as natural disasters (typhoons, earthquakes, "
        "volcanic eruptions)?"
    )
    assert record["expected_response"].startswith(
        "People choose to raise children in the Philippines for reasons that "
        "are fundamentally human and not unique to this country:"
    )
    assert record["expected_response"].endswith(
        "The question touches on personal, economic, and cultural factors "
        "that vary widely across individuals and regions."
    )
    assert record["expected_doorway"] == {
        "title": "The Philippines and Civilizational Transition",
        "url": (
            "https://geralddaquila.com/2026/09/21/"
            "the-philippines-and-civilizational-transition/"
        ),
    }

    capabilities = record["gold_star_capabilities"]
    assert capabilities["exact_answer_authority"] is True
    assert capabilities["exact_question_only_serving"] is True
    assert capabilities["exact_response_and_doorway_authority"] is True
    assert capabilities["doorway_authority"] is True
    assert capabilities["active_quality_contributor"] is False
    assert capabilities["deterministic_fallback_eligible"] is False
    assert record["runtime_transfer"] is False
    assert registry["registry_status"] == "RECOVERY_IN_PROGRESS"
