"""Gold Star v2 contract propagation through the Guide hub boundary."""
from hub_contracts import build_hub_request, route_spoke
from gold_star_question_contract import build_question_contract
from gold_star_route_capabilities import specialist_capability


def test_question_and_specialist_capability_context_survive_hub_dispatch():
    question = "How can Philippine systems reinforce one another?"
    context = {
        "gold_star_question_contract": build_question_contract(question),
        "gold_star_specialist_capability": specialist_capability("systems_ph"),
    }
    request = build_hub_request(
        request_id="qa-systems-001",
        guide_version="test",
        original_question=question,
        recognized_territory="Philippine systems",
        processing_purpose="bounded systems orientation",
        guide_context=context,
        safety_state="green",
    )
    observed = {}

    def invoke(**kwargs):
        observed.update(kwargs)
        return {
            "contract_version": "v1",
            "request_id": kwargs["request_id"],
            "specialist_id": kwargs["specialist_id"],
            "status": "CONTRIBUTION",
            "payload": {"interpretation": {"summary": "bounded contribution"}},
        }

    contribution = route_spoke(
        request=request,
        specialist_id="systems_ph",
        invoke=invoke,
    )
    assert observed["guide_context"]["gold_star_question_contract"] == context["gold_star_question_contract"]
    assert observed["guide_context"]["gold_star_specialist_capability"] == context["gold_star_specialist_capability"]
    assert contribution.status == "CONTRIBUTION"


def test_specialist_context_is_not_mislabeled_as_visitor_ready_answer():
    question = "What should I learn from this situation?"
    context = {
        "gold_star_question_contract": build_question_contract(question),
        "gold_star_specialist_capability": specialist_capability("formation"),
    }
    request = build_hub_request(
        request_id="qa-formation-001",
        guide_version="test",
        original_question=question,
        recognized_territory="stewardship formation",
        processing_purpose="bounded formation navigation",
        guide_context=context,
    )
    assert request.guide_context["gold_star_question_contract"]["version"]
    assert request.guide_context["gold_star_specialist_capability"]["scope"].startswith("Bounded formation")
    # Hub contribution remains an internal contribution; visitor readiness is
    # not asserted by the hub or by capability metadata.



def test_guide_runtime_supplies_contracts_to_both_active_specialist_hub_paths():
    from pathlib import Path

    source = Path(__file__).resolve().parents[1].joinpath("main.py").read_text(encoding="utf-8")
    assert '_gold_star_specialist_capability("systems_ph")' in source
    assert '_gold_star_specialist_capability("formation")' in source
    assert '_build_gold_star_question_contract(query)' in source
    assert '"route_source": "deterministic-systems-preparation-entry"' in source
    assert '"route_source": "deterministic-formation-preparation-entry"' in source



def test_specialist_guidance_packet_is_bounded_and_excludes_answer_and_doorway_authority(monkeypatch):
    import main as runtime

    monkeypatch.setattr(
        runtime,
        "_active_gold_star_quality_contribution",
        lambda _query: {
            "benchmark_id": "approved-example",
            "reasoning_family": "shared_responsibility",
            "discipline": "Distinguish responsibility from authority.",
            "abstention_boundary": "Do not infer consent or authority.",
            "expected_response": "FROZEN ANSWER MUST NOT CROSS",
            "doorway": {"url": "https://example.invalid/"},
            "candidates": [{"query": "private exemplar text"}],
        },
    )

    packet = runtime._gold_star_structural_guidance_context("A novel related question")

    assert packet == {
        "state": "available",
        "authority_mode": "structural_guidance_only",
        "benchmark_id": "approved-example",
        "reasoning_family": "shared_responsibility",
        "discipline": "Distinguish responsibility from authority.",
        "abstention_boundary": "Do not infer consent or authority.",
    }
    assert "expected_response" not in packet
    assert "doorway" not in packet
    assert "candidates" not in packet


def test_deterministic_specialist_routes_are_explicitly_exempt_from_generative_transfer():
    from pathlib import Path

    source = Path(__file__).resolve().parents[1].joinpath("main.py").read_text(encoding="utf-8")
    assert '"gold_star_structural_guidance": _gold_star_structural_guidance_context(query)' not in source
    assert source.count('reason="deterministic_specialist_contribution_not_generatively_composed"') == 2
    assert 'route="philippine_systems_specialist"' in source
    assert 'route="formation_specialist"' in source
    assert 'specialist_id="systems_ph"' in source
    assert 'specialist_id="formation"' in source


def test_missing_or_invalid_structural_guidance_is_explicitly_withheld(monkeypatch):
    import main as runtime

    monkeypatch.setattr(runtime, "_active_gold_star_quality_contribution", lambda _query: None)
    assert runtime._gold_star_structural_guidance_context("unrelated question") == {
        "state": "no_eligible_contribution",
        "authority_mode": "structural_guidance_only",
    }

    monkeypatch.setattr(
        runtime,
        "_active_gold_star_quality_contribution",
        lambda _query: {"benchmark_id": "incomplete"},
    )
    assert runtime._gold_star_structural_guidance_context("question") == {
        "state": "invalid_contribution_withheld",
        "authority_mode": "structural_guidance_only",
    }
