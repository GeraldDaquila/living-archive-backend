"""Regression tests for the bounded personal-healing / systemic-change answer recovery."""
import unittest

from general_guide_composition import (\n    _conceptual_relationship_recovery,\n    _has_healing_systemic_relationship_explanation,\n    enforce_final_response_quality_floor,\n)


class PersonalHealingInstitutionalChangeRecoveryTests(unittest.TestCase):
    QUESTION = "How does personal healing relate to institutional and cultural change?"

    def test_relationship_answer_explains_both_directions_and_multiple_levels(self):
        answer = _conceptual_relationship_recovery(self.QUESTION)
        self.assertIsNotNone(answer)
        text = answer.casefold()
        self.assertIn("personal healing", text)
        self.assertIn("institutional and cultural conditions", text)
        self.assertIn("the relationship also works in the other direction", text)
        self.assertIn("structural harms", text)
        self.assertIn("families, communities, organizations, and institutions", text)
        self.assertIn("proportionate to one's authority", text)
        self.assertIn("reciprocal", text)
        self.assertIn("not a claim that the living archive states a formal doctrine", text)

    def test_paraphrased_relationship_query_is_recovered(self):
        answer = _conceptual_relationship_recovery(
            "How can individual healing influence cultural and structural transformation?"
        )
        self.assertIsNotNone(answer)
        self.assertIn("The relationship is reciprocal", answer)

    def test_healing_only_question_does_not_receive_systemic_relationship_template(self):
        self.assertIsNone(_conceptual_relationship_recovery("What is personal healing?"))

    def test_institutional_change_only_question_does_not_receive_healing_template(self):
        self.assertIsNone(_conceptual_relationship_recovery("How should institutions change their culture?"))


if ( __name__ == "__main__" ):
    unittest.main()
