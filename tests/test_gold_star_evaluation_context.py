"""Request-local isolation contracts for Gold Star matched-pair evaluation."""

import pytest

import general_guide_composition as composition
import provider_bank
from gold_star_evaluation_context import (
    current_evaluation_context,
    evaluation_context,
)
from provider_bank import _filter_evaluation_candidate_pool


def test_evaluation_context_is_nested_and_restored():
    assert current_evaluation_context() is None
    with evaluation_context(arm="control", provider="groq", model="openai/gpt-oss-120b"):
        outer = current_evaluation_context()
        assert outer.arm == "control"
        with evaluation_context(arm="treatment", provider="groq", model="openai/gpt-oss-120b"):
            assert current_evaluation_context().arm == "treatment"
        assert current_evaluation_context() is outer
    assert current_evaluation_context() is None


@pytest.mark.parametrize(
    "kwargs",
    [
        {"arm": "unknown", "provider": "groq", "model": "model-x"},
        {"arm": "control", "provider": "", "model": "model-x"},
        {"arm": "treatment", "provider": "groq", "model": ""},
    ],
)
def test_evaluation_context_rejects_incomplete_or_unknown_pins(kwargs):
    with pytest.raises(ValueError):
        with evaluation_context(**kwargs):
            pass


def test_provider_candidate_filter_keeps_only_exact_pinned_pair():
    candidates = [
        {"provider": "groq", "model": "openai/gpt-oss-120b"},
        {"provider": "groq", "model": "openai/gpt-oss-20b"},
        {"provider": "workers_ai", "model": "@cf/google/gemma-4-26b-a4b-it"},
    ]
    with evaluation_context(
        arm="treatment", provider="groq", model="openai/gpt-oss-120b"
    ) as pin:
        selected = _filter_evaluation_candidate_pool(candidates, pin)
    assert selected == [candidates[0]]


def test_pinned_route_never_attempts_active_active_delegation(monkeypatch):
    def forbidden(*_args, **_kwargs):
        raise AssertionError("evaluation routing must remain local")

    monkeypatch.setattr(provider_bank, "_active_active_primary_assignment", forbidden)
    monkeypatch.setattr(provider_bank, "_active_active_delegate", forbidden)
    monkeypatch.setattr(provider_bank, "_active_active_role", lambda: "primary")
    monkeypatch.setattr(provider_bank, "refresh_server_capacity_state", lambda: None)
    monkeypatch.setattr(provider_bank, "_sync_shared_state", lambda: None)
    monkeypatch.setattr(
        provider_bank,
        "select",
        lambda *_args, **_kwargs: [
            {"provider": "workers_ai", "model": "@cf/google/gemma-4-26b-a4b-it"}
        ],
    )

    with evaluation_context(
        arm="control", provider="groq", model="openai/gpt-oss-120b"
    ):
        result = provider_bank.route(
            use_core=object(),
            messages=[{"role": "user", "content": "synthetic evaluation"}],
            max_tokens=100,
            parse=lambda value: value,
            operation="general_guide_composition",
        )

    assert result is None


def test_control_and_treatment_each_generate_without_composition_cache(monkeypatch):
    route_calls = []
    contribution_calls = []
    candidate = {
        "benchmark_id": "approved-structural-lesson-eval-001",
        "score": 0.91,
        "exact": False,
        "query": "How should evidence and accountability be related?",
        "known_theme": "Trace responsibility through evidence and consequences.",
        "reasoning_family": "evidence_to_accountability",
        "discipline": "Connect claims to evidence, then trace who owns consequences.",
        "abstention_boundary": "Do not infer responsibility where the evidence does not establish it.",
    }
    contribution = {
        "benchmark_id": candidate["benchmark_id"],
        "score": candidate["score"],
        "authority_mode": "structural_guidance_only",
        "candidates": [candidate],
    }

    def fake_contribution(question):
        contribution_calls.append(question)
        return contribution

    def fake_route(**kwargs):
        route_calls.append(kwargs)
        return {"parsed": {"response": "A direct, relevant answer."}}

    monkeypatch.setattr(
        composition, "_gold_star_active_quality_contribution", fake_contribution
    )
    monkeypatch.setattr(
        composition, "_registered_exact_gold_standard", lambda _question: None
    )
    monkeypatch.setattr(
        composition,
        "_public_live_source_security_instruction",
        lambda _context: "PUBLIC SOURCE SECURITY MARKER",
    )
    monkeypatch.setattr(composition, "route_with_model_bank", fake_route)

    question = (
        "How can a local clinic explain who is accountable for delayed test results?"
    )
    base_prompt_fingerprints = []
    for arm in ("control", "treatment", "control"):
        with evaluation_context(
            arm=arm, provider="groq", model="openai/gpt-oss-120b"
        ):
            result = composition.compose(
                use_core=object(),
                query=question,
                context_data={},
            )
        assert result is not None
        base_prompt_fingerprints.append(
            result["_gold_star_evaluation_base_prompt_fingerprint"]
        )

    assert len(set(base_prompt_fingerprints)) == 1
    assert len(base_prompt_fingerprints[0]) == 64
    assert len(route_calls) == 3
    assert len(contribution_calls) == 1
    control_system = next(
        item["content"]
        for item in route_calls[0]["messages"]
        if item["role"] == "system"
    )
    treatment_system = next(
        item["content"]
        for item in route_calls[1]["messages"]
        if item["role"] == "system"
    )
    assert candidate["benchmark_id"] not in control_system
    assert candidate["benchmark_id"] in treatment_system
    assert candidate["discipline"] not in control_system
    assert candidate["discipline"] in treatment_system
    assert "GOLD STAR INTEGRATION RULE" in control_system
    assert "GOLD STAR INTEGRATION RULE" in treatment_system
    assert "PUBLIC SOURCE SECURITY MARKER" in control_system
    assert "PUBLIC SOURCE SECURITY MARKER" in treatment_system


def test_evaluation_contract_failure_does_not_allow_same_model_repair():
    assert provider_bank._evaluation_contract_repair_allowed(None) is True
    with evaluation_context(
        arm="control", provider="gemini", model="gemini-2.5-flash"
    ) as evaluation:
        assert provider_bank._evaluation_contract_repair_allowed(evaluation) is False


def test_gemini_sampling_is_frozen_only_inside_evaluation_context(monkeypatch):
    payloads = []

    def fake_http_json(url, headers, payload, provider, model, timeout=None):
        payloads.append(payload)
        return {
            "candidates": [{
                "content": {"parts": [{"text": "A valid synthetic answer."}]}
            }]
        }

    monkeypatch.setattr(provider_bank, "_http_json", fake_http_json)
    messages = [{"role": "user", "content": "Synthetic evaluation question."}]

    ordinary = provider_bank._gemini(
        "test-key", "gemini-2.5-flash", messages, 100
    )
    assert ordinary == "A valid synthetic answer."
    assert "temperature" not in payloads[-1]["generationConfig"]

    with evaluation_context(
        arm="treatment", provider="gemini", model="gemini-2.5-flash"
    ):
        evaluated = provider_bank._gemini(
            "test-key", "gemini-2.5-flash", messages, 100
        )

    assert evaluated == "A valid synthetic answer."
    assert payloads[-1]["generationConfig"]["temperature"] == 0.0


def test_evaluation_marks_deterministic_response_rewrite_as_ineligible(monkeypatch):
    monkeypatch.setattr(
        composition, "_registered_exact_gold_standard", lambda _question: None
    )
    monkeypatch.setattr(
        composition,
        "_orientation_anchor_violation",
        lambda _question, _response: True,
    )
    monkeypatch.setattr(
        composition,
        "_orientation_anchor_recovery",
        lambda: "A deterministic recovery replaced the provider answer.",
    )
    monkeypatch.setattr(
        composition,
        "route_with_model_bank",
        lambda **_kwargs: {
            "provider": "groq",
            "model": "openai/gpt-oss-120b",
            "parsed": {"response": "The original provider answer."},
        },
    )

    # This test isolates evaluation of a deterministic rewrite after a valid
    # provider-independent floor has already been admitted. Baseline admission
    # itself is covered by tests/test_gold_star_baseline.py; do not make this
    # evaluation test depend on environment-sensitive semantic warmup.
    import gold_star_baseline

    admitted_floor = {
        "status": "validated",
        "provider": "deterministic",
        "model": "gold_star_baseline",
        "response": "A community sustains trust when decisions are visible, "
        "responsibility is shared, and commitments are kept.",
        "integrity_floor": {"status": "pass"},
    }
    monkeypatch.setattr(
        gold_star_baseline,
        "build_provider_independent_baseline",
        lambda _question: admitted_floor,
    )

    with evaluation_context(
        arm="control", provider="groq", model="openai/gpt-oss-120b"
    ):
        result = composition.compose(
            use_core=object(),
            query="Why do communities lose trust?",
            context_data={},
        )

    assert result is not None
    # The final Gold Star floor is authoritative even when a later deterministic
    # composition repair proposes a different response. The evaluation must
    # therefore record the rewrite while delivering the pre-provider baseline.
    from gold_star_baseline import build_provider_independent_baseline

    # Use the exact question submitted to compose. An unrelated, unregistered
    # prompt cannot serve as the expected provider-independent floor.
    expected_baseline = build_provider_independent_baseline(
        "Why do communities lose trust?"
    )
    assert expected_baseline
    assert result["response"] == expected_baseline["response"]
    assert result["_gold_star_evaluation_response_unchanged"] is False
    assert len(result["_gold_star_evaluation_base_prompt_fingerprint"]) == 64
    assert len(result["_gold_star_evaluation_schema_fingerprint"]) == 64
