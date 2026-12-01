from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
LIVE_WORKFLOWS = (
    ".github/workflows/gold-star-v2-qa-live-acceptance.yml",
    ".github/workflows/source-attribution-correction-live-acceptance.yml",
    ".github/workflows/noncoercive-support-live-acceptance.yml",
    ".github/workflows/nonprofit-mission-care-live-visitor-acceptance.yml",
    ".github/workflows/contemplative-accountability-live-acceptance.yml",
)


def test_production_or_provider_backed_visitor_acceptance_is_opt_in():
    for relative_path in LIVE_WORKFLOWS:
        workflow = (ROOT / relative_path).read_text(encoding="utf-8")
        assert "workflow_dispatch:" in workflow, relative_path
        assert not re.search(r"(?m)^  push:", workflow), relative_path


def test_source_attribution_pull_request_path_remains_local():
    workflow = (ROOT / ".github/workflows/source-attribution-correction-live-acceptance.yml").read_text(encoding="utf-8")
    assert "pull_request:" in workflow
    assert 'http://127.0.0.1:10001' in workflow
    assert "RUN_LOCAL_QA=true" in workflow


def test_general_guide_composition_primary_visitor_acceptance_is_explicitly_opt_in():
    workflow = (ROOT / ".github/workflows/general-guide-composition-contract.yml").read_text(encoding="utf-8")
    assert "workflow_dispatch:" in workflow
    assert "run_live_primary:" in workflow
    assert "default: false" in workflow
    assert "if: github.event_name == 'workflow_dispatch' && inputs.run_live_primary == true" in workflow
    assert "if: github.event_name == 'push'" not in workflow
