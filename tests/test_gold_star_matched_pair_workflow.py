from pathlib import Path


def _workflow_text():
    return (
        Path(__file__).resolve().parents[1]
        / ".github/workflows/gold-star-matched-pair-candidate.yml"
    ).read_text(encoding="utf-8")


def test_harness_contract_runs_on_pull_requests_without_provider_calls():
    workflow = _workflow_text()
    assert "matched-pair-contract:" in workflow
    assert "matched-pair-local:" in workflow
    assert "needs: matched-pair-contract" in workflow
    assert "Run matched-pair harness contract tests" in workflow
    assert "Run Provider Bank-selected matched control/treatment captures" in workflow
    assert "pull_request:" in workflow
    assert "workflow_dispatch:" in workflow
    assert "default: false" in workflow


def test_provider_capture_requires_explicit_manual_opt_in_from_main():
    workflow = _workflow_text()
    assert "run_provider_capture:" in workflow
    assert "type: boolean" in workflow
    assert "github.event_name == 'workflow_dispatch'" in workflow
    assert "github.ref == 'refs/heads/main'" in workflow
    assert "inputs.run_provider_capture == true" in workflow
    assert "github.event_name == 'pull_request'" not in workflow
    assert "qa/gold-star-matched-pair-main-1969" not in workflow


def test_candidate_local_capture_uses_provider_bank_without_hardcoded_llm():
    workflow = _workflow_text()
    assert "USE_GUIDE_EVALUATION_PROVIDER_ORDER" not in workflow
    # Provider credentials are wired only into the manually opted-in capture job;
    # provider/model routing remains dynamic rather than hardcoded.
    assert "GROQ_API_KEY: ${{ secrets.GROQ_API_KEY }}" in workflow
    assert "OPENROUTER_API_KEY: ${{ secrets.OPENROUTER_API_KEY }}" in workflow
    assert "GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}" in workflow
    assert "MISTRAL_API_KEY: ${{ secrets.MISTRAL_API_KEY }}" in workflow
    assert "NVIDIA_API_KEY: ${{ secrets.NVIDIA_API_KEY }}" in workflow
    assert "--provider-bank" in workflow
    assert "--provider groq" not in workflow
    assert "--model openai/gpt-oss-120b" not in workflow
    assert "scripts/capture_gold_star_matched_pairs.py" in workflow
    assert "actions/checkout@v4" in workflow
    assert "gold-star-blind-review-" in workflow
    assert "gold-star-unblinding-evidence-" in workflow
    assert "paired-evaluation-template.json" in workflow
    assert "--inter-call-delay-seconds 65" in workflow
    assert "--provider-timeout-seconds 10" in workflow
    assert ".onrender.com" not in workflow


def test_candidate_local_runner_uses_existing_provider_pins_and_complete_asgi_boundary():
    source = (
        Path(__file__).resolve().parents[1]
        / "scripts/capture_gold_star_matched_pairs.py"
    ).read_text(encoding="utf-8")
    assert "evaluation_context(arm=arm, provider=provider, model=model)" in source
    assert 'client.post("/api/query"' in source
    assert "httpx.ASGITransport(app=main.app)" in source
    assert "semantic_application_certified" in source
    assert "unblinding-key.json" in source


def test_matched_pair_case_file_is_wired_into_the_workflow():
    workflow = _workflow_text()
    assert "docs/qa/gold_star_matched_pair_cases.json" in workflow


def test_existing_mirror_capture_workflow_remains_main_only():
    workflow = (
        Path(__file__).resolve().parents[1]
        / ".github/workflows/gold-star-wp3-paired-capture.yml"
    ).read_text(encoding="utf-8")
    assert "branches: [main]" in workflow
    assert "living-archive-backend-mirror.onrender.com" in workflow
    assert "matched-pair-local:" not in workflow

def test_provider_capture_has_no_push_trigger_and_requires_manual_opt_in():
    workflow = _workflow_text()
    assert "push:" not in workflow
    assert "github.event_name == 'push'" not in workflow
    assert "github.event_name == 'workflow_dispatch'" in workflow
    assert "github.ref == 'refs/heads/main'" in workflow
    assert "inputs.run_provider_capture == true" in workflow
    assert "qa/gold-star-matched-pair-candidate-2017-20261125" not in workflow
    assert "github.event_name == 'pull_request'" not in workflow

def test_candidate_local_capture_publishes_run_reference_for_blind_review():
    workflow = _workflow_text()
    assert "issues: write" in workflow
    assert "Publish capture run reference to PR #2018" in workflow
    assert "gh pr comment 2018" in workflow
    assert "actions/runs/" in workflow

 
def test_capture_script_selects_currently_eligible_provider_bank_lane():
    source = (
        Path(__file__).resolve().parents[1]
        / "scripts/capture_gold_star_matched_pairs.py"
    ).read_text(encoding="utf-8")
    assert "fingerprintable = []" in source
    assert "chosen = _choose_provider_candidate(fingerprintable, \"\", \"\")" in source
    assert "No provider calls were made." in source
    assert "currently eligible lane from the Provider Bank" in source
    assert "args.provider, args.model" not in source


def test_gold_star_95_case_set_enables_candidate_local_treatment_only():
    workflow = _workflow_text()
    assert 'CASE_SET: ${{ inputs.case_set }}' in workflow
    assert 'docs/qa/ale_gold_star_95_matched_pair_cases.json' in workflow
    assert 'CAPTURE_ARGS+=(--candidate-local)' in workflow
    assert 'python scripts/capture_gold_star_matched_pairs.py' in workflow


def test_pr_contract_job_runs_candidate_local_capture_validity_tests():
    workflow = _workflow_text()
    assert "tests/test_gold_star_capture_validity.py" in workflow
    assert "tests/test_gold_star_95_candidate_local_injection.py" in workflow
    assert "matched-pair-contract:" in workflow
    assert "matched-pair-local:" in workflow
    assert "inputs.run_provider_capture == true" in workflow


def test_pinned_provider_capture_rejects_candidate_code_not_on_dispatched_main():
    workflow = (
        Path(__file__).resolve().parents[1]
        / ".github/workflows/pinned-gold-star-candidate-capture.yml"
    ).read_text(encoding="utf-8")
    assert "github.ref == 'refs/heads/main'" in workflow
    assert "inputs.authorize_provider_capture == true" in workflow
    assert "CANDIDATE_COMMIT: ${{ inputs.candidate_commit }}" in workflow
    assert "DISPATCHED_MAIN_SHA: ${{ github.sha }}" in workflow
    assert '[[ "$CANDIDATE_COMMIT" == "$DISPATCHED_MAIN_SHA" ]]' in workflow
    assert "Refusing candidate-controlled source" in workflow
    assert "ref: ${{ github.sha }}" in workflow
    assert "ref: ${{ inputs.candidate_commit }}" not in workflow


def test_pinned_provider_credentials_are_scoped_to_capture_step_only():
    workflow = (
        Path(__file__).resolve().parents[1]
        / ".github/workflows/pinned-gold-star-candidate-capture.yml"
    ).read_text(encoding="utf-8")
    before_capture, capture_and_after = workflow.split(
        "      - name: Run bounded Provider Bank candidate-local matched capture",
        maxsplit=1,
    )
    assert "secrets." not in before_capture
    capture_step = capture_and_after.split(
        "      - name: Upload blinded review package", maxsplit=1
    )[0]
    expected_secret_names = {
        "PINECONE_API_KEY",
        "PINECONE_INDEX_NAME",
        "GROQ_API_KEY",
        "OPENROUTER_API_KEY",
        "GEMINI_API_KEY",
        "GOOGLE_GEMINI_API_KEY",
        "MISTRAL_API_KEY",
        "NVIDIA_API_KEY",
        "CLOUDFLARE_API_TOKEN",
        "CLOUDFLARE_ACCOUNT_ID",
    }
    secret_names = {
        line.split("${{ secrets.", 1)[1].split(" }}", 1)[0]
        for line in workflow.splitlines()
        if "${{ secrets." in line
    }
    capture_secret_names = {
        line.split("${{ secrets.", 1)[1].split(" }}", 1)[0]
        for line in capture_step.splitlines()
        if "${{ secrets." in line
    }
    assert secret_names == expected_secret_names
    assert capture_secret_names == expected_secret_names
