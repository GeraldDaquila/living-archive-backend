import unittest

from archive_relational_synthesis_contract import (
    build_archive_relational_synthesis_instruction,
    is_archive_relational_synthesis_question,
)


class ArchiveRelationalSynthesisContractTests(unittest.TestCase):
    def test_archive_fragmentation_question_activates_contract(self):
        question = (
            "How does the Archive turn fragmentation into coherent "
            "understanding without erasing complexity?"
        )
        self.assertTrue(is_archive_relational_synthesis_question(question))
        instruction = build_archive_relational_synthesis_instruction(question)
        self.assertIn("Coherence is a navigable map", instruction)
        self.assertIn("Convergence is not proof", instruction)
        self.assertIn("contradiction must remain visible", instruction)
        self.assertIn("trace each conclusion to its sources", instruction)

    def test_generic_archive_question_does_not_activate_contract(self):
        self.assertFalse(
            is_archive_relational_synthesis_question(
                "What is the purpose of the Living Archive?"
            )
        )
        self.assertEqual(
            build_archive_relational_synthesis_instruction(
                "What is the purpose of the Living Archive?"
            ),
            "",
        )

    def test_unrelated_synthesis_question_does_not_activate_contract(self):
        self.assertFalse(
            is_archive_relational_synthesis_question(
                "How do teams synthesize their weekly project metrics?"
            )
        )

    def test_empty_question_is_safe(self):
        self.assertFalse(is_archive_relational_synthesis_question(""))
        self.assertEqual(build_archive_relational_synthesis_instruction(""), "")


if __name__ == "__main__":
    unittest.main()
