import re

from deterministic_answer_recovery import compose_recovery
from general_guide_composition import is_generic_nonanswer, is_meta_answer_failure

RELATED_QUERY = "What safeguards help local decision-making remain accountable when authority is decentralized?"
UNRELATED_QUERY = "What is a practical way to prune tomato plants for healthy growth?"


def _words(text):
    return set(re.findall(r"[a-z0-9]+", text.casefold()))


def test_decentralized_accountability_related_query_has_substantive_fallback():
    answer = compose_recovery(RELATED_QUERY)
    assert len(answer) >= 180
    assert len(_words(answer) & {"local", "decentralization", "decentralized", "accountability", "responsibility", "oversight"}) >= 2
    assert not is_generic_nonanswer(RELATED_QUERY, answer)
    assert not is_meta_answer_failure(answer)


def test_tomato_pruning_unrelated_query_stays_on_its_own_subject():
    answer = compose_recovery(UNRELATED_QUERY)
    assert len(answer) >= 80
    assert _words(answer) & {"tomato", "tomatoes", "plant", "plants", "prune", "pruning", "garden", "gardening"}
    assert not is_generic_nonanswer(UNRELATED_QUERY, answer)
    assert not is_meta_answer_failure(answer)


def test_fallbacks_are_family_based_not_exact_query_lookup():
    related_variant = "How can local decision-making in a decentralized community stay transparent, reviewed, and answerable to residents?"
    tomato_variant = "How should I trim tomato suckers to support good garden growth?"
    assert len(compose_recovery(related_variant)) >= 180
    assert len(compose_recovery(tomato_variant)) >= 80
