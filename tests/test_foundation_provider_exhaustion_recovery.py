"""Regression coverage for provider-exhaustion answer recovery in The Guide."""

import unittest
from unittest.mock import patch

import main


class FoundationProviderExhaustionRecoveryTests(unittest.TestCase):
    @patch("main._basic_inquiry_round1_deterministic_response")
    def test_exact_cache_outage_question_keeps_technical_deliverable_when_providers_fail(
        self, deterministic_response
    ):
        deterministic_response.return_value = {
            "response": "Start by defining the outcome the change must achieve.",
            "doorway_title": "",
            "provider": "deterministic_question_preserving_recovery",
            "model": "",
        }
        query = (
            "A response is generated during a provider outage and then cached. "
            "How should USE ensure that a degraded or incomplete response is not "
            "subsequently served as a normal high-quality answer?"
        )
        result = main._basic_inquiry_provider_exhaustion_response(
            query, {}, {}, recommendation_available=False
        )
        answer = result["response"].casefold()
        self.assertEqual(result["provider"], "bounded_provider_outage_cache_quality_recovery")
        self.assertTrue(result["response"].startswith("A system should admit a response"))
        self.assertFalse(main._basic_inquiry_has_internal_implementation_language(result["response"]))
        self.assertNotIn("USE", result["response"])
        for required in (
            "exact final visitor answer", "provider outage is a health signal",
            "authoritative final quality floor", "response digest",
            "validate the receipt schema", "reject and evict",
            "final visitor-delivery boundary", "race-safe",
        ):
            self.assertIn(required, answer)
        self.assertNotIn("start by defining the outcome", answer)
        self.assertIsNone(result["recommendation"])
        self.assertIsNone(result["canonical_doorway"])
        deterministic_response.assert_not_called()

    def test_cache_outage_recovery_recognizes_normalized_clause_and_rejects_adjacent_questions(self):
        from deterministic_answer_recovery import (
            compose_recovery,
            is_provider_outage_cache_quality_question,
        )
        normalized_clause = (
            "How should USE ensure that a degraded or incomplete response is not "
            "subsequently served as a normal high-quality answer?"
        )
        self.assertTrue(is_provider_outage_cache_quality_question(normalized_clause))
        answer = compose_recovery(normalized_clause).casefold()
        self.assertIn("response digest", answer)
        self.assertIn("final visitor-delivery boundary", answer)
        unrelated = "How should I improve an incomplete response to a personal email?"
        self.assertFalse(is_provider_outage_cache_quality_question(unrelated))

    def test_technical_cache_quality_question_short_circuits_before_provider_or_retrieval(self):
        full_question = (
            "A response is generated during a provider outage and then cached. "
            "How should USE ensure that a degraded or incomplete response is not "
            "subsequently served as a normal high-quality answer?"
        )
        normalized_question = (
            "How should USE ensure that a degraded or incomplete response is not "
            "subsequently served as a normal high-quality answer?"
        )
        for query in (full_question, normalized_question):
            result = main._basic_inquiry_response(query)
            self.assertEqual(result["route_source"], "provider_outage_cache_quality_early_boundary")
            self.assertEqual(result["processing"], "provider_outage_cache_quality_early_answer")
            self.assertGreater(len(result["response"]), 1200)
            self.assertEqual(result["response_provenance"]["provider"], "provider_outage_cache_quality_contract_v1")
            self.assertFalse(result["response_provenance"]["llm_invoked"])
            self.assertIsNone(result["recommendation"])
            self.assertIsNone(result["canonical_doorway"])
            self.assertFalse(main._basic_inquiry_has_internal_implementation_language(result["response"]))
            from deterministic_answer_recovery import has_provider_outage_cache_quality_recovery
            self.assertTrue(has_provider_outage_cache_quality_recovery(result["response"]))

    def test_provider_exhaustion_recovery_matches_the_actual_normalized_question(self):
        normalized_clause = (
            "How should USE ensure that a degraded or incomplete response is not "
            "subsequently served as a normal high-quality answer?"
        )
        result = main._basic_inquiry_provider_exhaustion_response(
            normalized_clause, {}, {}, recommendation_available=False
        )
        self.assertEqual(result["provider"], "bounded_provider_outage_cache_quality_recovery")
        self.assertIn("response digest", result["response"].casefold())
        self.assertFalse(main._basic_inquiry_has_internal_implementation_language(result["response"]))

    def test_cache_outage_recovery_recognizes_paraphrase_but_not_generic_decision_questions(self):
        from deterministic_answer_recovery import (
            compose_recovery,
            is_provider_outage_cache_quality_question,
        )
        paraphrase = (
            "When providers time out, what prevents an incomplete USE answer from "
            "being reused from cache as verified?"
        )
        self.assertTrue(is_provider_outage_cache_quality_question(paraphrase))
        answer = compose_recovery(paraphrase).casefold()
        self.assertIn("provider health describes the route", answer)
        self.assertIn("final quality contract determines", answer)
        unrelated = "How should an organization make a consequential change responsibly?"
        self.assertFalse(is_provider_outage_cache_quality_question(unrelated))
        self.assertNotIn("response digest", compose_recovery(unrelated).casefold())

    @patch("main._basic_inquiry_round1_deterministic_response")
    def test_symbolic_collective_life_keeps_a_grounded_answer_when_all_providers_fail(
        self, deterministic_response
    ):
        deterministic_response.return_value = {
            "response": "A useful starting point is to identify the mechanisms at work.",
            "doorway_title": "Collective Nervous Systems: How Cultures Regulate Human Coherence",
            "provider": "deterministic_question_preserving_recovery",
            "model": "",
        }

        result = main._basic_inquiry_provider_exhaustion_response(
            "How do myths, symbols, and stories organize collective life?",
            {},
            {},
            recommendation_available=True,
        )

        from gold_star_response_floor import evaluate_response_floor

        self.assertEqual(
            result["provider"],
            "bounded_social_mechanism_provider_exhaustion_recovery",
        )
        self.assertIn("coastal village", result["response"])
        self.assertIn("shared watch rota", result["response"])
        self.assertEqual(
            result["doorway_title"],
            "Collective Nervous Systems: How Cultures Regulate Human Coherence",
        )
        floor = evaluate_response_floor(
            "How do myths, symbols, and stories organize collective life?",
            {"ok": True, "response": result["response"]},
        )
        self.assertEqual(floor["status"], "pass", floor)

    @patch("main._compose_provider_exhaustion_recovery")
    @patch("main._basic_inquiry_round1_deterministic_response")
    def test_living_archive_definition_survives_provider_exhaustion(
        self, deterministic_response, provider_recovery
    ):
        deterministic_response.return_value = {
            "response": "I couldn't verify a reliable answer from the material available.",
            "doorway_title": "",
            "provider": "deterministic_question_preserving_recovery",
            "model": "",
        }

        result = main._basic_inquiry_provider_exhaustion_response(
            "What is the Living Archive?",
            {},
            {},
            recommendation_available=False,
        )

        self.assertEqual(
            result["provider"],
            "bounded_foundation_provider_exhaustion_recovery",
        )
        self.assertIn("connected body of essays", result["response"])
        self.assertIn("finding your bearings", result["response"])
        self.assertIn("Recover, Remember, Apply, and Refine", result["response"])
        self.assertEqual(len(result["response"].split("\n\n")), 3)
        self.assertEqual(result["doorway_title"], "")
        self.assertIsNone(result["recommendation"])
        provider_recovery.assert_not_called()

    @patch("main._compose_provider_exhaustion_recovery")
    @patch("main._basic_inquiry_round1_deterministic_response")
    def test_foundation_recovery_does_not_capture_unrelated_questions(
        self, deterministic_response, provider_recovery
    ):
        deterministic_response.return_value = {
            "response": "I couldn't verify a reliable answer from the material available.",
            "doorway_title": "",
            "provider": "deterministic_question_preserving_recovery",
            "model": "",
        }
        provider_recovery.return_value = (
            "I couldn't verify a reliable answer from the material available."
        )

        result = main._basic_inquiry_provider_exhaustion_response(
            "What is a library?",
            {},
            {},
            recommendation_available=False,
        )

        provider_recovery.assert_called_once()
        self.assertNotEqual(
            result.get("provider"),
            "bounded_foundation_provider_exhaustion_recovery",
        )

    @patch("main._basic_inquiry_round1_deterministic_response")
    def test_reflective_conceptual_question_survives_full_provider_exhaustion_boundary(
        self, deterministic_response
    ):
        deterministic_response.return_value = {
            "response": "I couldn't verify a reliable answer from the material available.",
            "doorway_title": "",
            "provider": "deterministic_question_preserving_recovery",
            "model": "",
        }

        result = main._basic_inquiry_provider_exhaustion_response(
            "How can hope be disciplined rather than naïve?",
            {},
            {},
            recommendation_available=False,
        )

        answer = result["response"]
        self.assertEqual(result["provider"], "bounded_provider_exhaustion_recovery")
        self.assertEqual(len(answer.split("\n\n")), 3)
        self.assertTrue(answer.startswith("Hope can be disciplined"))
        self.assertIn("uncertainty", answer.casefold())
        self.assertNotIn("Start by defining the outcome", answer)
        self.assertNotIn("responsibilities that cannot be lost", answer)

    @patch("main._basic_inquiry_round1_deterministic_response")
    def test_explicit_practical_question_keeps_practical_provider_exhaustion_recovery(
        self, deterministic_response
    ):
        deterministic_response.return_value = {
            "response": "I couldn't verify a reliable answer from the material available.",
            "doorway_title": "",
            "provider": "deterministic_question_preserving_recovery",
            "model": "",
        }

        result = main._basic_inquiry_provider_exhaustion_response(
            "How can an organization make a consequential change responsibly?",
            {},
            {},
            recommendation_available=False,
        )

        self.assertIn("Start by defining the outcome", result["response"])
        self.assertIn("compare realistic options", result["response"])


if __name__ == "__main__":
    unittest.main()


def test_algorithmic_bias_question_uses_mechanism_first_recovery():
    answer = main._compose_provider_exhaustion_recovery(
        "How can algorithmic systems scale existing biases or institutional failures?"
    )
    lowered = answer.casefold()
    assert "ranking system" in lowered
    assert "feedback loops" in lowered
    assert "not mean an algorithm is always the original cause" in lowered
    assert answer.count("\n\n") == 2

def test_consequential_action_question_survives_full_provider_exhaustion_boundary():
    with patch("main._basic_inquiry_round1_deterministic_response") as deterministic_response:
        deterministic_response.return_value = {
            "response": "I couldn't verify a reliable answer from the material available.",
            "doorway_title": "",
            "provider": "deterministic_question_preserving_recovery",
            "model": "",
        }

        result = main._basic_inquiry_provider_exhaustion_response(
            "How should people act when the future is uncertain but consequential?",
            {},
            {},
            recommendation_available=False,
        )

    answer = result["response"]
    assert result["provider"] == "bounded_provider_exhaustion_recovery"
    assert len(answer.split("\n\n")) == 3
    assert answer.startswith("When a decision has serious consequences")
    assert "preserves room to learn and correct" in answer
    assert "signals for review" in answer
    assert "accountable" in answer
    assert "AI" not in answer
    assert "civilizational" not in answer.casefold()
    assert "Distinguish strain and transition" not in answer


def test_early_cache_integrity_answer_passes_the_final_task_specific_quality_floor():
    from gold_star_response_floor import evaluate_response_floor

    query = (
        "A response is generated during a provider outage and then cached. "
        "How should USE ensure that a degraded or incomplete response is not "
        "subsequently served as a normal high-quality answer?"
    )
    payload = main._basic_inquiry_response(query)
    floor = evaluate_response_floor(query, payload)

    assert floor["status"] == "pass"
    assert floor["semantic_shadow"]["question_type"] == "technical_cache_integrity"
    assert floor["semantic_enforcement"]["enforced"] is True
    assert floor["semantic_enforcement"]["status"] == "pass"
    assert all(check["passed"] for check in floor["semantic_shadow"]["checks"])
