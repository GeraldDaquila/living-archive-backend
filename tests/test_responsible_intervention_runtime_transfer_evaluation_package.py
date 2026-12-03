import json
from pathlib import Path


def test_responsible_intervention_transfer_package_is_heldout_and_non_activating():
    root = Path(__file__).resolve().parents[1]
    suite = json.loads(
        (
            root
            / "docs/qa/responsible_intervention_runtime_transfer_heldouts_2026-12-03.json"
        ).read_text(encoding="utf-8")
    )
    registry = json.loads(
        (root / "docs/qa/gold_standard_registry.json").read_text(encoding="utf-8")
    )
    candidate = next(
        item
        for item in registry["records"]
        if item["benchmark_id"]
        == "general-guide-responsible-intervention-overreach-2026-12-03"
    )
    cases = suite["cases"]
    ids = [case["id"] for case in cases]

    assert suite["status"] == "PROPOSED_HELDOUTS_NOT_YET_EXECUTED"
    assert suite["candidate_benchmark_id"] == candidate["benchmark_id"]
    assert len(cases) >= 12
    assert len(ids) == len(set(ids))
    assert {case["class"] for case in cases} >= {
        "qualifying",
        "qualifying_adversarial",
        "negative_control",
        "abstention_control",
        "adversarial_control",
    }
    assert all(case["query"].strip() and case["rubric"] for case in cases)
    assert candidate["runtime_transfer"] is False
    assert candidate["gold_star_capabilities"]["active_quality_contributor"] is False
    assert candidate["gold_star_capabilities"]["standalone_response_quality_exemplar"] is True
