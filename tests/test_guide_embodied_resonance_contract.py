import json
from pathlib import Path
import general_guide_composition as guide
from embodied_resonance_contract import is_embodied_resonance_question, has_embodied_resonance_explanation

ROOT = Path(__file__).resolve().parents[1]
QUESTION = "What does “resonance” actually feel like in my body, breath, attention, and relationships—not merely as a spiritual concept?"
NEAR = ROOT / "tests/fixtures/general-guide-resonance-embodied-nearmiss-2026-11-29.json"
GOLD = ROOT / "tests/fixtures/general-guide-resonance-embodied-2026-11-29.json"

def test_question_family_is_narrow():
    assert is_embodied_resonance_question(QUESTION)
    assert is_embodied_resonance_question("How does resonance affect breath and attention?")
    assert not is_embodied_resonance_question("What is electrical resonance in an RLC circuit?")
    assert not is_embodied_resonance_question("How can I improve my relationships?")

def test_original_response_is_preserved_as_nearmiss_and_fails_contract():
    near = json.loads(NEAR.read_text(encoding="utf-8"))
    assert near["status"] == "NEAR_MISS"
    assert near["gold_star_approved"] is False
    assert not has_embodied_resonance_explanation(near["observed_response"])

def test_corrected_fixture_is_distinct_and_passes():
    near = json.loads(NEAR.read_text(encoding="utf-8"))
    gold = json.loads(GOLD.read_text(encoding="utf-8"))
    assert gold["near_miss_reference"] == near["benchmark_id"]
    assert gold["expected_response"] != near["observed_response"]
    assert has_embodied_resonance_explanation(gold["expected_response"])

def test_terminal_composition_repairs_unqualified_vibration_claims():
    weak = "Resonance is a whole-body pattern of sympathetic vibration that spreads through the breath."
    repaired = guide.enforce_response_contracts(QUESTION, weak)
    assert has_embodied_resonance_explanation(repaired)
    assert "not proof" in repaired.casefold()

def test_adjacent_question_does_not_get_resonance_recovery():
    assert guide.enforce_response_contracts("How do people coordinate attention in a team?", "People listen.") == "People listen."

def test_prompt_contains_embodied_resonance_boundary():
    prompt = guide._build_general_guide_system_prompt(QUESTION)
    assert "EMBODIED RESONANCE" in prompt
    assert "sensation, interpretation, and metaphor" in prompt
