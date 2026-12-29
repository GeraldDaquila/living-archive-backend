from pathlib import Path

from response_provenance_contract import build_deterministic_recovery_provenance


def test_deterministic_recovery_preserves_known_upstream_llm_invocation():
    result = build_deterministic_recovery_provenance(
        {
            "provider": "legacy-provider",
            "model": "legacy-model",
            "response_provenance": {
                "class": "llm",
                "provider": "upstream-provider",
                "model": "upstream-model",
                "llm_invoked": True,
            },
        },
        provider="bounded-final-recovery",
        model=None,
    )
    assert result["class"] == "deterministic_recovery"
    assert result["llm_invoked"] is True
    assert result["upstream_class"] == "llm"
    assert result["upstream_provider"] == "upstream-provider"
    assert result["upstream_model"] == "upstream-model"
    assert result["llm_candidate_admitted"] is False


def test_deterministic_recovery_preserves_known_no_invocation():
    result = build_deterministic_recovery_provenance(
        {"response_provenance": {"class": "deterministic_by_design", "llm_invoked": False}},
        provider="bounded-final-recovery",
        model=None,
    )
    assert result["llm_invoked"] is False
    assert result["upstream_class"] == "deterministic_by_design"


def test_deterministic_recovery_marks_missing_invocation_as_unknown():
    result = build_deterministic_recovery_provenance(
        {"response_provenance": {"class": "provider_assisted_recovery"}},
        provider="bounded-final-recovery",
        model=None,
    )
    assert "llm_invoked" not in result
    assert result["llm_invocation_status"] == "not_recorded_upstream"


def test_deterministic_recovery_preserves_existing_origin_across_multiple_finalizers():
    result = build_deterministic_recovery_provenance(
        {
            "response_provenance": {
                "class": "deterministic_by_design",
                "provider": "first-finalizer",
                "llm_invoked": True,
                "upstream_class": "llm",
                "upstream_provider": "original-provider",
                "upstream_model": "original-model",
            }
        },
        provider="second-finalizer",
        model=None,
        provenance_class="deterministic_by_design",
    )
    assert result["llm_invoked"] is True
    assert result["upstream_class"] == "llm"
    assert result["upstream_provider"] == "original-provider"
    assert result["upstream_model"] == "original-model"


def test_final_visitor_recovery_sites_use_the_shared_provenance_contract():
    source = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")
    assert source.count("build_deterministic_recovery_provenance(") >= 6
    assert "bounded_stewardship_under_incomplete_knowledge_recovery" in source
    assert "bounded_power_responsibility_relational_synthesis" in source
    assert "verified_archive_feedback_loop_recovery" in source
    assert "honest_semantic_failure" in source
