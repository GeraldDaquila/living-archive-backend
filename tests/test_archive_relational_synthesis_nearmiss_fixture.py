import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/general-guide-archive-fragmentation-coherence-nearmiss-2026-12-07.json"
REGISTRY = ROOT / "docs/qa/gold_standard_registry.json"
BENCHMARK_ID = "general-guide-archive-fragmentation-coherence-near-miss-2026-12-07"


def test_screenshot_nearmiss_is_preserved_immutably_and_not_approved():
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    record = next(r for r in registry["records"] if r["benchmark_id"] == BENCHMARK_ID)
    assert fixture["disposition"] == "IMMUTABLE_NEAR_MISS"
    assert fixture["question"] == record["query"]
    assert fixture["response"] == record["expected_response"]
    assert fixture["doorway"]["title"] == record["expected_doorway"]["title"]
    assert fixture["doorway"]["url"] is None
    assert record["status"] == "RECOVERED_DIAGNOSTIC_FIXTURE_NOT_GOLD_STANDARD"
    assert record["runtime_transfer"] is False
    assert record.get("gold_star_number") is None
    assert not record.get("gold_star_capabilities")
    assert record["doorway_status"] == "VISIBLE_TITLE_ONLY_URL_UNVERIFIED"
    assert all(r["benchmark_id"] != BENCHMARK_ID or r["status"] != "USER_APPROVED_GOLD_STANDARD" for r in registry["records"])
