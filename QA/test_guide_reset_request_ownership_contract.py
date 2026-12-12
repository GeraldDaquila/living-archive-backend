"""Source-contract regression for Guide main-query reset ownership fencing.

This is a static contract check, not a browser/runtime race test. The delayed-response
browser acceptance remains required before release.
"""
from pathlib import Path
import re
import unittest

SOURCE = Path("wordpress/living-archive-guide-v489.247-response-integrity.js")


def function_body(source: str, name: str) -> str:
    match = re.search(
        rf"function {re.escape(name)}\\s*\\([^)]*\\)\\s*\\{{",
        source,
    )
    if not match:
        raise AssertionError(f"Missing function: {name}")
    start = match.end()
    depth = 1
    for index in range(start, len(source)):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
            if depth == 0:
                return source[start:index]
    raise AssertionError(f"Unclosed function: {name}")


class GuideResetOwnershipContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = SOURCE.read_text(encoding="utf-8")
        cls.reset = function_body(cls.source, "resetGuideConversationHistory")
        cls.submit = function_body(cls.source, "useGuideSubmit")

    def test_reset_invalidates_active_request_before_clearing_history(self):
        invalidation = "guideActiveRequestToken = ++guideRequestSequence;"
        clearing = "guideConversationHistory = [];"
        self.assertIn(invalidation, self.reset)
        self.assertLess(self.reset.index(invalidation), self.reset.index(clearing))

    def test_new_query_claims_token_after_reset(self):
        reset = self.submit.index("resetGuideConversationHistory();")
        claim = self.submit.index("guideActiveRequestToken = requestToken;")
        self.assertLess(reset, claim)
        self.assertIn("var requestToken = ++guideRequestSequence;", self.submit)

    def test_response_is_discarded_after_async_json_if_ownership_changed(self):
        json_parse = self.submit.index("await res.json();")
        ownership_guard = self.submit.index(
            "if (guideActiveRequestToken !== requestToken) return;",
            json_parse,
        )
        safety_render = self.submit.index("hasAuthoritativeSafetyPayload", json_parse)
        self.assertLess(json_parse, ownership_guard)
        self.assertLess(ownership_guard, safety_render)

    def test_error_and_finally_cannot_publish_or_reenable_stale_controls(self):
        catch = self.submit.index("catch (error)")
        finally_block = self.submit.index("finally")
        error_render_guard = "guideActiveRequestToken === requestToken && responseText"
        finally_guard = "if (guideActiveRequestToken !== requestToken) return;"
        self.assertIn(error_render_guard, self.submit[catch:finally_block])
        self.assertIn(finally_guard, self.submit[finally_block:])


if __name__ == "__main__":
    unittest.main()
