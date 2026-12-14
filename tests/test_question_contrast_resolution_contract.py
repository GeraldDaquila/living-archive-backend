"""Regression tests for query-sensitive contrast answer resolution."""
import unittest

from question_contrast_resolution_contract import evaluate_contrast_resolution

QUESTION = "What makes accountability developmental rather than punitive?"
GENERIC_SCREENSHOT_ANSWER = (
    "The question about What makes accountability developmental rather than punitive "
    "can be approached by first identifying the main issue and the decision or "
    "understanding at stake. A useful answer should distinguish what is established "
    "from what is inferred rather than fill gaps with confidence.\n\n"
    "The next step is to examine the most relevant facts, relationships, and plausible "
    "explanations. Ask which evidence would distinguish them, whose perspective may be "
    "missing, and whether any assumption is doing more work than the facts justify.\n\n"
    "This provides a grounded starting point without pretending to know details the "
    "question has not supplied. Where the evidence is incomplete, say what can "
    "reasonably be concluded and what remains open."
)
SUBSTANTIVE_ANSWER = (
    "Punitive accountability looks backward to establish fault and impose a penalty, "
    "whereas developmental accountability holds a person responsible while using the "
    "event to learn, repair harm, and prevent recurrence. The difference is not "
    "consequences versus no consequences: proportionate consequences can remain, but "
    "they are paired with correction, capability-building, and follow-up. Developmental "
    "accountability must not excuse repeated harm or deny affected people protection."
)


class ContrastResolutionContractTests(unittest.TestCase):
    def test_generic_screenshot_template_fails_to_resolve_contrast(self):
        result = evaluate_contrast_resolution(QUESTION, GENERIC_SCREENSHOT_ANSWER)
        self.assertEqual(result["status"], "fail")
        self.assertEqual(result["reason"], "generic_process_template_repeats_question_without_resolving_contrast")

    def test_question_echo_plus_generic_process_shell_fails(self):
        result = evaluate_contrast_resolution(QUESTION, GENERIC_SCREENSHOT_ANSWER)
        self.assertEqual(result["status"], "fail")
        self.assertEqual(
            result["reason"],
            "generic_process_template_repeats_question_without_resolving_contrast",
        )

    def test_substantive_contrast_answer_passes(self):
        result = evaluate_contrast_resolution(QUESTION, SUBSTANTIVE_ANSWER)
        self.assertEqual(result["status"], "pass")

    def test_different_from_question_form_is_supported(self):
        result = evaluate_contrast_resolution(
            "How is coaching different from punishment?",
            "Coaching develops capability, whereas punishment primarily imposes a consequence."
        )
        self.assertEqual(result["status"], "pass")

    def test_difference_between_question_form_is_supported(self):
        result = evaluate_contrast_resolution(
            "What is the difference between punishment and coaching?",
            "Punishment imposes a consequence, while coaching develops capability and supports learning."
        )
        self.assertEqual(result["status"], "pass")

    def test_noncontrast_question_is_not_applicable(self):
        result = evaluate_contrast_resolution(
            "What is institutional memory?",
            "Institutional memory preserves knowledge and context across changes in staff."
        )
        self.assertEqual(result["status"], "not_applicable")

    def test_brief_direct_contrast_answer_can_pass(self):
        result = evaluate_contrast_resolution(
            "How is coaching different from punishment?",
            "Coaching develops capability, whereas punishment primarily imposes a consequence."
        )
        self.assertEqual(result["status"], "pass")


if __name__ == "__main__":
    unittest.main()
