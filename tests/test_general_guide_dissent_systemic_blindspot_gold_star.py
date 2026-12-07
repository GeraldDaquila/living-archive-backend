import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs" / "qa" / "gold_star_registry.json"
FIXTURE = ROOT / "tests" / "fixtures" / "general_guide_dissent_systemic_blindspot_gold_star.json"
BENCHMARK_ID = "general-guide-leader-dissent-systemic-blindspot-2026-12-07"
QUESTION = "How should a leader respond to dissent that exposes a systemic blind spot?"
ANSWER = "When a leader hears dissent that points to a systemic blind spot, the response should be a deliberate, structured process that turns criticism into learning rather than defensiveness. First, listen actively: set aside judgment, ask clarifying questions, and repeat back what you heard to confirm understanding. Second, evaluate the claim against evidence and the organization's stated values—does the dissent reveal a gap in policy, practice, or culture?\n\nThird, engage stakeholders: bring together those who raised the issue and those who can help diagnose the root cause, ensuring psychological safety so that others feel free to speak. Fourth, design a corrective action plan that includes measurable goals, responsible parties, and a timeline, and communicate this plan transparently to the wider group.\n\nFinally, monitor and iterate: track progress, solicit feedback, and adjust the plan as new information emerges. This cycle—listen, evaluate, engage, act, and iterate—creates a culture where dissent is seen as a vital diagnostic tool and systemic blind spots are addressed before they grow.\n\nThe approach aligns with stewardship and servant-leadership principles found in the archive: leaders who treat criticism as information, who foster psychological safety, and who act transparently tend to build more resilient, adaptive organizations."


def test_dissent_systemic_blindspot_is_user_approved_standalone_quality_exemplar():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    records = [r for r in registry["records"] if r["benchmark_id"] == BENCHMARK_ID]
    assert len(records) == 1
    record = records[0]
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["query"] == QUESTION
    assert record["expected_response"] == ANSWER
    assert record["explicit_user_elevation_approval"] is True
    assert record["user_reviewed_response"] is True
    assert record["runtime_transfer"] is False
    assert record["numbering_status"] == "UNASSIGNED"
    assert record["numbering_unassigned_reason_code"] == "NO_SERIAL_ALLOCATION_REQUESTED"
    capabilities = record["gold_star_capabilities"]
    assert capabilities["generation_class"] == "user_approved_response_quality_exemplar"
    assert capabilities["standalone_response_quality_exemplar"] is True
    assert capabilities["exact_answer_authority"] is False
    assert capabilities["active_quality_contributor"] is False
    assert capabilities["deterministic_fallback_eligible"] is False
    assert fixture["benchmark_id"] == BENCHMARK_ID
    assert fixture["query"] == QUESTION
    assert fixture["expected_response"] == ANSWER
    assert fixture["runtime_transfer"] is False
    assert fixture["provenance"]["screenshot_sha256"] == record["provenance"]["screenshot_sha256"]
