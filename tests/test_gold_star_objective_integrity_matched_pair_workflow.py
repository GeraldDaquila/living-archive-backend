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
