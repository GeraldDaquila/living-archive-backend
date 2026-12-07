import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CANDIDATE_PATH = ROOT / "docs" / "qa" / "adaptive_learning_candidate_lessons.json"
REGISTRY_PATH = ROOT / "docs" / "qa" / "gold_standard_registry.json"
TRANSFER_REVIEW_PATH = ROOT / "docs" / "qa" / "gold_star_qualitative_transfer_review.json"


def test_stewardship_without_paternalism_is_a_separate_inactive_learning_candidate():
    data = json.loads(CANDIDATE_PATH.read_text(encoding="utf-8"))
    item = next(x for x in data["candidates"] if x["candidate_id"] == "stewardship_without_paternalism_accountable_agency_v1")
    governance = data["governance"]
    assert item["state"] == "CANDIDATE_NOT_ACTIVE"
    assert governance["activation_state"] == "CANDIDATE_ONLY_NOT_ACTIVE"
    assert governance["runtime_injection"] is False
    assert governance["production_effect"] is False
    assert all(value is False for value in item["prohibited_capabilities"].values())


def test_candidate_does_not_change_gold_star_or_active_transfer_inventory():
    data = json.loads(CANDIDATE_PATH.read_text(encoding="utf-8"))
    item = data["candidates"][0]
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    review = json.loads(TRANSFER_REVIEW_PATH.read_text(encoding="utf-8"))
    records = {x["benchmark_id"]: x for x in registry["records"]}
    source = records[item["source_benchmark_id"]]
    assert source["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert source["runtime_transfer"] is False
    assert source["gold_star_capabilities"]["active_quality_contributor"] is False
    assert source["gold_star_capabilities"]["exact_answer_authority"] is True
    assert item["candidate_id"] not in records
    assert source["benchmark_id"] not in {x["benchmark_id"] for x in review["entries"]}
    assert item["candidate_id"] not in {x["benchmark_id"] for x in review["entries"]}


def test_candidate_teaches_reasoning_discipline_not_fixed_answer_or_checklist():
    data = json.loads(CANDIDATE_PATH.read_text(encoding="utf-8"))
    item = data["candidates"][0]
    discipline = item["proposed_transferable_discipline"].lower()
    assert "distinguish the responsibility to care from the authority to decide" in discipline
    assert "proportionate to the actual setting" in discipline
    assert "fixed checklist" in discipline
    assert any("Do not equate every exercise of authority with paternalism." == x for x in item["abstention_and_boundary_rules"])
    assert any("Do not present the seven safeguards in the source answer as a universal or exhaustive governance checklist." == x for x in item["abstention_and_boundary_rules"])


def test_candidate_has_held_out_adversarial_evaluation_before_any_activation():
    data = json.loads(CANDIDATE_PATH.read_text(encoding="utf-8"))
    item = data["candidates"][0]
    plan = item["evaluation_plan"]
    assert plan["mode"] == "OFFLINE_HELD_OUT_CANDIDATE_EVALUATION_ONLY"
    assert plan["minimum_distinct_scenarios"] >= 8
    assert len(plan["scenario_families"]) >= 8
    assert plan["pass_conditions"]
    assert "explicit user approval and a separately reviewed activation change" in data["governance"]["promotion_requires"][-1].casefold()
