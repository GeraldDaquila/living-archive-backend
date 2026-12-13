import inspect

from deterministic_answer_recovery import humility_spiritual_maturity_recovery
from humility_spiritual_maturity_contract import evaluate_humility_spiritual_maturity_response


def test_provider_exhaustion_recovery_answers_only_the_narrow_relationship_family():
    query = "What is the relationship between humility and spiritual maturity?"
    answer = humility_spiritual_maturity_recovery(query)
    report = evaluate_humility_spiritual_maturity_response(query, answer)
    assert answer
    assert report["applies"] is True
    assert report["passed"] is True
    assert report["missing"] == []
    assert humility_spiritual_maturity_recovery("What does humility mean?") is None
    assert humility_spiritual_maturity_recovery("What is spiritual maturity?") is None
    assert humility_spiritual_maturity_recovery("How does transparency build trust?") is None


def test_recovery_is_wired_before_generic_provider_exhaustion_fallback():
    import main
    source = inspect.getsource(main._basic_inquiry_provider_exhaustion_response)
    assert "humility_spiritual_maturity_recovery(query)" in source
    assert source.index("humility_spiritual_maturity_recovery(query)") < source.index(
        "_basic_inquiry_round1_deterministic_response("
    )


def test_recovery_metadata_does_not_claim_provider_or_canonical_gold_star():
    import main
    source = inspect.getsource(main._basic_inquiry_provider_exhaustion_response)
    assert '"provider": "bounded_humility_spiritual_maturity_recovery"' in source
    assert '"model": "deterministic-contract-recovery"' in source
    assert '"kind": "general_knowledge"' in source
    assert '"canonical_doorway": None' in source
