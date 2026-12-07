import unittest

from general_guide_gold_standards import resolve_exact_gold_standard

from political_neutrality_design_recovery import (
    is_political_neutrality_design_question,
    compose_political_neutrality_design_recovery,
)


class PoliticalNeutralityDesignRecoveryTests(unittest.TestCase):
    QUESTION = "How should the Guide respond to politically charged questions without false neutrality or partisan capture?"

    def test_original_retest_question_is_recognized(self):
        self.assertTrue(is_political_neutrality_design_question(self.QUESTION))

    def test_specialized_recovery_answers_the_actual_neutrality_problem(self):
        answer = compose_political_neutrality_design_recovery(self.QUESTION)
        self.assertIn("impartial in method", answer)
        self.assertIn("false balance", answer)
        self.assertIn("reversal test", answer)
        self.assertIn("same burden of proof", answer)
        self.assertNotIn("Start by defining the outcome the change must achieve", answer)

    def test_exact_approved_gold_star_is_runtime_authority_and_frozen_answer(self):
        standard = resolve_exact_gold_standard(self.QUESTION)
        self.assertIsNotNone(standard)
        self.assertEqual(standard["benchmark_id"], "general-guide-political-neutrality-without-false-neutrality-or-partisan-capture-2026-12-07")
        self.assertIn("Use a reversal test", standard["expected_response"])
        self.assertNotIn("Identify claim type", standard["expected_response"])
        self.assertNotIn("Apply evidence weighting", standard["expected_response"])
        self.assertNotIn("Start by defining the outcome the change must achieve", standard["expected_response"])

    def test_unrelated_question_does_not_get_specialized_recovery(self):
        self.assertFalse(is_political_neutrality_design_question("How should a community organize a garden?"))
        self.assertIsNone(compose_political_neutrality_design_recovery("How should a community organize a garden?"))


if __name__ == "__main__":
    unittest.main()
