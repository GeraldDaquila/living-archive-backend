from pathlib import Path


def test_objective_integrity_pilot_uses_provider_bank_dynamic_lane():
    workflow = (Path(__file__).resolve().parents[1] / ".github/workflows/objective-integrity-matched-pair.yml").read_text(encoding="utf-8")
    assert "Provider Bank" in workflow
    assert "--provider-bank" in workflow
    assert "USE_LLM_PROVIDER_ORDER: \"groq\"" not in workflow
    assert "--provider groq" not in workflow
    assert "--model qwen/qwen3.8-27b" not in workflow
    assert "objective_integrity_matched_pair_cases_provider_bank.json" in workflow
    for credential in (
        "GROQ_API_KEY", "OPENROUTER_API_KEY", "GEMINI_API_KEY",
        "GOOGLE_GEMINI_API_KEY", "MISTRAL_API_KEY", "NVIDIA_API_KEY",
        "CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ACCOUNT_ID",
    ):
        assert credential in workflow


def test_provider_capture_requires_explicit_manual_opt_in_from_main():
    workflow = (Path(__file__).resolve().parents[1] / ".github/workflows/objective-integrity-matched-pair.yml").read_text(encoding="utf-8")
    assert "concurrency:" in workflow
    assert "cancel-in-progress: true" in workflow
    assert "workflow_dispatch:" in workflow
    assert "github.event_name == 'workflow_dispatch'" in workflow
    assert "github.ref == 'refs/heads/main'" in workflow
    assert "inputs.run_provider_capture == true" in workflow
    assert "push:" not in workflow
    assert "github.event_name == 'push'" not in workflow
    assert "github.event_name == 'pull_request' &&" not in workflow


def test_adaptation_evaluation_ci_is_part_of_pilot_contract():
    workflow = (Path(__file__).resolve().parents[1] / ".github/workflows/objective-integrity-matched-pair.yml").read_text(encoding="utf-8")
    assert "tests/test_gold_star_adaptation_evaluation.py" in workflow


def test_capture_job_attests_outputs_with_github_workflow_provenance():
    workflow = (Path(__file__).resolve().parents[1] / ".github/workflows/objective-integrity-matched-pair.yml").read_text(encoding="utf-8")
    capture_job = workflow.split("  matched-pair-capture:", 1)[1]
    assert "id-token: write" in capture_job
    assert "attestations: write" in capture_job
    assert "uses: actions/attest@v4" in capture_job
    assert "matched-pair-evidence.json" in capture_job
    assert "blind-review-package.json" in capture_job
    assert "unblinding-key.json" in capture_job
    assert "paired-evaluation-template.json" in capture_job
    assert "Generate signed GitHub provenance attestations for capture outputs" in capture_job
    # GitHub attestation proves workflow/artifact origin and digest, not the truth
    # of provider-reported invocation fields or semantic quality.
    assert "run_provider_capture:" in workflow
    assert "default: false" in workflow


def test_partial_checkpoint_upload_runs_after_failure_or_cancellation():
    workflow = (Path(__file__).resolve().parents[1] / ".github/workflows/objective-integrity-matched-pair.yml").read_text(encoding="utf-8")
    checkpoint_step = workflow.split("Preserve partial arm checkpoint", 1)[1].split("Generate signed GitHub", 1)[0]
    assert "if: failure() || cancelled()" in checkpoint_step
    assert "capture-progress.json" in checkpoint_step
    assert "retention-days: 7" in checkpoint_step
