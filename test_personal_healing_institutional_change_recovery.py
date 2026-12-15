"""Regression tests for the bounded personal-healing / systemic-change answer recovery."""
import unittest

from gold_star_response_floor import apply_response_floor_boundary, evaluate_response_floor, _requires_personal_healing_systemic_change_relationship

from general_guide_composition import (
    _conceptual_relationship_recovery,
    _has_healing_systemic_relationship_explanation,
    enforce_final_response_quality_floor,
)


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


    def test_final_quality_boundary_repairs_neighboring_responsibility_answer(self):
        candidate = {
            "response": (
                "Noticing a broken system can leave you feeling responsible for fixing it. "
                "Your responsibility is the contribution you can reasonably make. "
                "The wider system belongs to people with authority and resources. "
                "You can offer one improvement without owning the entire process. "
                "What part can you influence?"
            ),
            "response_shape": "reflective",
        }
        repaired = enforce_final_response_quality_floor(self.QUESTION, candidate)
        self.assertEqual(
            repaired["quality_recovery"],
            "personal_healing_systemic_change_relationship",
        )
        self.assertTrue(_has_healing_systemic_relationship_explanation(repaired["response"]))
        self.assertIn("The relationship is reciprocal", repaired["response"])

    def test_substantive_reciprocal_answer_passes_topic_validator(self):
        answer = _conceptual_relationship_recovery(self.QUESTION)
        self.assertTrue(_has_healing_systemic_relationship_explanation(answer))


    def test_shared_final_visitor_boundary_recovers_neighboring_answer(self):
        payload = {
            "ok": True,
            "query": self.QUESTION,
            "response": (
                "Noticing a broken system can leave you feeling responsible for fixing it. "
                "Your responsibility is the contribution you can reasonably make. "
                "The wider system belongs to people with authority and resources. "
                "You can offer one improvement without owning the entire process. "
                "What part can you influence?"
            ),
            "intent": "TOPICAL_INQUIRY",
        }
        repaired, status = apply_response_floor_boundary(self.QUESTION, payload, 200)
        self.assertEqual(status, 200)
        self.assertEqual(
            repaired["visitor_transport_recovery"]["recovery_kind"],
            "personal_healing_institutional_cultural_change_relationship",
        )
        self.assertIn("The relationship also works in the other direction", repaired["response"])
        self.assertIn("shared structural responsibility", repaired["response"].casefold())

    def test_registered_recovery_is_not_vetoed_by_generic_semantic_shadow(self):
        payload = {
            "ok": True,
            "query": self.QUESTION,
            "response": _conceptual_relationship_recovery(self.QUESTION),
            "intent": "TOPICAL_INQUIRY",
            "processing": "personal_healing_systemic_change_final_boundary_recovery",
        }
        floor = evaluate_response_floor(self.QUESTION, payload)
        self.assertEqual(floor["status"], "pass")
        self.assertEqual(floor["semantic_enforcement"]["status"], "pass")
        self.assertFalse(floor["semantic_certification"])

    def test_shared_boundary_topic_trigger_is_narrow(self):
        self.assertTrue(_requires_personal_healing_systemic_change_relationship(self.QUESTION))
        self.assertFalse(_requires_personal_healing_systemic_change_relationship("What is personal healing?"))
        self.assertFalse(_requires_personal_healing_systemic_change_relationship("How should institutions change culture?"))

if ( __name__ == "__main__" ):
    unittest.main()

    def test_recovery_is_reapplied_after_terminal_continuation_rewrites_answer(self):
        from general_guide_composition import apply_terminal_response_contract
        payload = {
            "ok": False,
            "query": self.QUESTION,
            "response": "The Guide could not provide an answer that met its response standards. Please try rephrasing your question.",
            "error_type": "response_standards_abstention",
            "intent": "TOPICAL_INQUIRY",
        }
        # Simulate the late final-composition rewrite observed in the visitor screenshot.
        payload = apply_terminal_response_contract(self.QUESTION, payload)
        repaired, status = apply_response_floor_boundary(self.QUESTION, payload, 503)
        self.assertEqual(status, 200)
        self.assertTrue(repaired.get("ok"))
        self.assertEqual(
            repaired["visitor_transport_recovery"]["recovery_kind"],
            "personal_healing_institutional_cultural_change_relationship",
        )
        self.assertIn("The relationship is reciprocal", repaired["response"])
