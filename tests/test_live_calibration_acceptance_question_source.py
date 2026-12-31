import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "live-guide-dual-service-e2e.yml"
FIXTURE = ROOT / "tests" / "fixtures" / "general-guide-calibration-set-two-gold-stars-2026-12-25.json"


def test_live_smoke_uses_exact_seven_screenshot_questions_from_canonical_fixture():
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    records = fixture["records"]
    workflow = WORKFLOW.read_text(encoding="utf-8")
    assert len(records) == 7
    assert "tests/fixtures/general-guide-calibration-set-two-gold-stars-2026-12-25.json" in workflow
    assert "record.get(\"query\")" in workflow
    assert "record.get(\"source_screenshot\")" in workflow
    assert '"method_only_required": index in {2, 6}' in workflow
    assert '"archive_required": index in {1, 5}' in workflow
    assert '"minimum_references": 2 if index in {1, 5} else 0' in workflow
    assert '"no_false_semantic_certification"' in workflow
    assert '"visible_source_citations"' in workflow
    assert "record.get(\"screenshot_sha256\")" in workflow\n    assert "re.fullmatch(r\"[0-9a-f]{64}\", screenshot_sha256)" in workflow
    assert "questions = []" in workflow
    assert "Explain the constitutional foundations of the Living Archive" not in workflow
    assert [record["benchmark_id"] for record in records] == [
        "general-guide-t4-codex-source-precedence-2026-12-25",
        "general-guide-credible-source-contradiction-handling-2026-12-25",
        "general-guide-governance-effectiveness-evidence-2026-12-25",
        "general-guide-institutional-power-anti-capture-safeguards-2026-12-25",
        "general-guide-regenerative-community-principle-to-action-2026-12-25",
        "general-guide-incomplete-evidence-bounded-answering-2026-12-25",
        "general-guide-cross-scale-governance-principle-transfer-2026-12-25",
    ]


def test_fixture_is_input_only_not_gold_star_admission():
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert "not approved Gold Stars" in fixture["admission_boundary"]
    assert "Stage 2 requires the user's successful live review and explicit approval" in fixture["admission_boundary"]
