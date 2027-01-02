import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "live-guide-dual-service-e2e.yml"
FIXTURE = ROOT / "tests" / "fixtures" / "december-31-2026-seven-question-visitor-calibration.json"
RECOVERY_TESTS = ROOT / "tests" / "test_screenshot_calibration_recovery_contract.py"


def test_live_smoke_uses_exact_december_31_screenshot_questions():
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    records = fixture["records"]
    workflow = WORKFLOW.read_text(encoding="utf-8")
    recovery_tests = RECOVERY_TESTS.read_text(encoding="utf-8")

    assert len(records) == 7
    assert "tests/fixtures/december-31-2026-seven-question-visitor-calibration.json" in workflow
    assert "general-guide-calibration-set-two-gold-stars-2026-12-25.json" not in workflow
    assert "DEC31-SCREENSHOT-Q1" in fixture["records"][0]["benchmark_id"]
    assert "DEC31-SCREENSHOT-Q7" in fixture["records"][6]["benchmark_id"]
    assert "not_generic_unavailable" in workflow
    assert "no_unearned_gold_star_admission" in workflow
    assert "DUAL-SERVICE FOURTEEN-PROMPT VISITOR ACCEPTANCE" in workflow
    assert "DUAL-SERVICE DECEMBER 31 SEVEN-QUESTION VISITOR ACCEPTANCE" not in workflow

    # The prompt text in the provenance fixture must exactly match the
    # seven source prompts used by the screenshot recovery contract tests.
    namespace = {}
    exec(compile(recovery_tests, str(RECOVERY_TESTS), "exec"), namespace)
    assert [record["query"] for record in records] == namespace["QUESTIONS"]

    for record in records:
        assert record["source_screenshot"].startswith("image(20261231-10")
        assert len(record["screenshot_sha256"]) == 64
        assert all(c in "0123456789abcdef" for c in record["screenshot_sha256"])


def test_live_smoke_rejects_generic_unavailable_even_when_http_is_200():
    workflow = WORKFLOW.read_text(encoding="utf-8")
    assert '"the guide is temporarily unavailable"' in workflow
    assert '"please try again shortly"' in workflow
    assert '"substantive_answer": len(answer) >= 400' in workflow
    assert '"response_alias_consistent"' in workflow


def test_fixture_is_separate_from_gold_star_admission_and_december_25_set():
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert "test input only" in fixture["purpose"].casefold()
    assert "no gold star admission" in fixture["purpose"].casefold()
    assert "general-guide-calibration-set-two-gold-stars-2026-12-25.json" not in (
        FIXTURE.read_text(encoding="utf-8")
    )
