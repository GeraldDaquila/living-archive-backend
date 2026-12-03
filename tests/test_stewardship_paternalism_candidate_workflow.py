from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github/workflows/stewardship-paternalism-candidate-provider-capture.yml"


def test_provider_capture_workflow_is_manual_opt_in_and_main_only():
    source = WORKFLOW.read_text(encoding="utf-8")
    assert "workflow_dispatch:" in source
    assert "default: false" in source
    assert "inputs.run_provider_capture == true" in source
    assert "github.ref == 'refs/heads/main'" in source
    assert "pull_request:" not in source
    assert "push:" not in source
    assert "schedule:" not in source


def test_provider_capture_workflow_preflights_bank_and_harness_selects_evidence_lane_no_render():
    source = WORKFLOW.read_text(encoding="utf-8")
    assert "provider_bank.candidates" in source
    assert "chosen = eligible[0]" not in source
    assert 'output.write(f"provider={provider}' not in source
    assert 'output.write(f"model={model}' not in source
    assert "capture harness makes final evidence-capable selection" in source
    assert "Preflight does not select a capture lane" in source
    assert "evidence-capable subset" in source
    assert "--provider-bank" in source
    assert "GROQ_API_KEY" not in source
    assert "FAIL CLOSED: Provider Bank has no eligible lane" in source
    assert "--provider-timeout-seconds 10" in source
    assert "--inter-call-delay-seconds 65" in source
    assert "capture_stewardship_paternalism_candidate_pairs.py" in source
    assert "render" not in source.casefold()
    assert "runtime_activation_authorized" in source



def test_capture_artifact_uploads_require_successful_capture():
    source = WORKFLOW.read_text(encoding="utf-8")
    assert source.count("if: success()") == 2
    assert "if: always()" not in source
