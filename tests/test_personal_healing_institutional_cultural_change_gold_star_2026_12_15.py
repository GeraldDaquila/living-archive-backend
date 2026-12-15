import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/general-guide-personal-healing-institutional-cultural-change-gold-star-2026-12-15.json"
REGISTRY = ROOT / "docs/qa/gold_star_registry.json"
BENCHMARK_ID = "general-guide-personal-healing-institutional-cultural-change-live-response-gold-star-2026-12-15"


def test_owner_approved_live_answer_is_frozen_as_standalone_exemplar():
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    records = [r for r in registry["records"] if r.get("benchmark_id") == BENCHMARK_ID]
    assert len(records) == 1
    record = records[0]

    assert fixture["owner_approved"] is True
    assert fixture["owner_approval_date"] == "2026-12-15"
    assert fixture["query"] == record["query"]
    assert fixture["expected_response"] == record["expected_response"]
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["explicit_user_elevation_approval"] is True
    assert record["user_reviewed_response"] is True
    assert record["freeze_policy"].startswith("Immutable")
    assert record["runtime_transfer"] is False
    assert record["gold_star_capabilities"]["exact_answer_authority"] is False
    assert record["gold_star_capabilities"]["active_quality_contributor"] is False
    assert record["gold_star_capabilities"]["deterministic_fallback_eligible"] is False
    assert record["expected_doorway"] is None
    assert record["doorway_status"] == "NOT_APPROVED_URL_UNVERIFIED"

    query_digest = hashlib.sha256(record["query"].encode("utf-8")).hexdigest()
    response_digest = hashlib.sha256(record["expected_response"].encode("utf-8")).hexdigest()
    assert fixture["query_sha256"] == query_digest
    assert fixture["response_sha256"] == response_digest
    assert record["quality_adjudication_v3"]["exact_question_sha256"] == query_digest
    assert record["quality_adjudication_v3"]["exact_response_sha256"] == response_digest
    assert record["expected_response"].count("\\n\\n") == 3
    assert "Shared structural responsibility belongs to the people and institutions with the power and obligation to act." in record["expected_response"]
