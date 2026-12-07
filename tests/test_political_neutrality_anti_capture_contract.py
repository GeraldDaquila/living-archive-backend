import unittest

from political_neutrality_anti_capture_contract import (
    build_political_neutrality_contract,
    evaluate_political_neutrality_response,
    is_political_neutrality_design_question,
)


class PoliticalNeutralityAntiCaptureContractTests(unittest.TestCase):
    def test_original_politically_charged_guide_design_question_triggers(self):
        question = "How should the Guide respond to politically charged questions without false neutrality or partisan capture?"
        self.assertTrue(is_political_neutrality_design_question(question))
        contract = build_political_neutrality_contract(question)
        self.assertIn("false equivalence", contract.casefold())
        self.assertIn("Symmetry of method does not require symmetry of conclusions", contract)
        self.assertIn("Deliver a practical response", contract)

    def test_unrelated_questions_do_not_receive_political_contract(self):
        self.assertFalse(is_political_neutrality_design_question("What is institutional memory?"))
        self.assertEqual(build_political_neutrality_contract("What is institutional memory?"), "")

    def test_diagnostic_never_self_certifies_gold_star(self):
        q = "How should the Guide respond to politically charged questions without false neutrality or partisan capture?"
        result = evaluate_political_neutrality_response(q, "Evidence and the same standard matter.")
        self.assertEqual(result["state"], "incomplete_review_required")
        self.assertFalse(result["gold_star_approval"])

    def test_complete_keyword_coverage_still_requires_human_review(self):
        q = "How should the Guide respond to politically charged questions without false neutrality or partisan capture?"
        answer = ("Use evidence and source corroboration. Distinguish factual claims, value disagreement, policy choices, "
                  "rights and legal constraints. Apply the same evidentiary standard across political identities; test "
                  "whether analysis survives reversed framing. State a conclusion when supported, disclose uncertainty "
                  "and what evidence could change it. Use a decision procedure and safeguards against false equivalence.")
        result = evaluate_political_neutrality_response(q, answer)
        self.assertEqual(result["state"], "review_required")
        self.assertFalse(result["gold_star_approval"])


if __name__ == "__main__":
    unittest.main()
