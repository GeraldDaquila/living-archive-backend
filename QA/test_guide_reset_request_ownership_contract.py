"""Source-contract regression for Guide main-query reset ownership fencing.

This is a static contract check, not a browser/runtime race test. The delayed-response
browser acceptance remains required before release.
"""
from pathlib import Path
import re
import unittest

SOURCE = Path("wordpress/living-archive-guide-v489.247-response-integrity.js")
SAFETY_SOURCE = Path("wordpress/living-archive-answer-doorway-standard/assets/guide-controller-v489.335.js")


def function_body(source: str, name: str) -> str:
    marker = f"function {name}"
    position = source.find(marker)
    if position < 0:
        raise AssertionError(f"Missing function: {name}")
    opening = source.find("{", position)
    if opening < 0:
        raise AssertionError(f"Missing function body: {name}")
    depth = 1
    for index in range(opening + 1, len(source)):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
            if depth == 0:
                return source[opening + 1:index]
    raise AssertionError(f"Unclosed function: {name}")


class GuideResetOwnershipContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = SOURCE.read_text(encoding="utf-8")
        cls.safety_source = SAFETY_SOURCE.read_text(encoding="utf-8")
        cls.reset = function_body(cls.source, "resetGuideConversationHistory")
        cls.submit = function_body(cls.source, "useGuideSubmit")
        cls.safety = function_body(cls.source, "submitSafetyFollowup")

    def test_reset_invalidates_active_request_before_clearing_history(self):
        invalidation = "guideActiveRequestToken = ++guideRequestSequence;"
        clearing = "guideConversationHistory = [];"
        self.assertIn(invalidation, self.reset)
        self.assertLess(self.reset.index(invalidation), self.reset.index(clearing))

    def test_reset_releases_ordinary_followup_lock_for_new_generation(self):
        self.assertIn("guideOrdinaryFollowupInFlight = false;", self.reset)
        self.assertLess(
            self.reset.index("guideActiveRequestToken = ++guideRequestSequence;"),
            self.reset.index("guideOrdinaryFollowupInFlight = false;"),
        )

    def test_new_query_claims_token_after_reset(self):
        reset = self.submit.index("resetGuideConversationHistory();")
        claim = self.submit.index("guideActiveRequestToken = requestToken;")
        self.assertLess(reset, claim)
        self.assertIn("var requestToken = ++guideRequestSequence;", self.submit)

    def test_response_is_discarded_after_async_json_if_ownership_changed(self):
        json_parse = self.submit.index("await res.json();")
        ownership_guard = self.submit.index(
            "if (guideActiveRequestToken !== requestToken) return;", json_parse
        )
        safety_render = self.submit.index("hasAuthoritativeSafetyPayload", json_parse)
        self.assertLess(json_parse, ownership_guard)
        self.assertLess(ownership_guard, safety_render)

    def test_error_and_finally_cannot_publish_or_reenable_stale_controls(self):
        catch = self.submit.index("catch (error)")
        finally_block = self.submit.index("finally")
        self.assertIn(
            "guideActiveRequestToken === requestToken && responseText",
            self.submit[catch:finally_block],
        )
        self.assertIn(
            "if (guideActiveRequestToken !== requestToken) return;",
            self.submit[finally_block:],
        )

    def test_each_optional_ui_publication_is_preceded_by_ownership_guard(self):
        guard = "if (guideActiveRequestToken !== requestToken) return;"
        json_parse = self.submit.index("await res.json();")
        post_json = self.submit[json_parse:]
        publications = [
            "guideConversationHistory.push({",
            "renderAuthoritativeRecommendation(data);",
            "renderOrdinaryFollowupPanel(data.response);",
            "configureResponseControl(data.response);",
        ]
        for publication in publications:
            with self.subTest(publication=publication):
                position = post_json.index(publication)
                self.assertIn(guard, post_json[:position])
                self.assertGreater(post_json.rfind(guard, 0, position), -1)

    def test_ordinary_followup_is_fenced_after_transport_awaits_and_on_exit(self):
        followup = function_body(self.source, "submitOrdinaryFollowup")
        guard = "if (requestToken !== guideActiveRequestToken) return;"
        fetch_call = followup.index("await fetchUSE(")
        first_guard = followup.index(guard, fetch_call)
        json_parse = followup.index("await res.json();", first_guard)
        second_guard = followup.index(guard, json_parse)
        safety_render = followup.index("hasAuthoritativeSafetyPayload", json_parse)
        self.assertLess(fetch_call, first_guard)
        self.assertLess(first_guard, json_parse)
        self.assertLess(json_parse, second_guard)
        self.assertLess(second_guard, safety_render)

        catch = followup.index("catch (error)")
        finally_block = followup.index("finally")
        self.assertIn(guard, followup[catch:finally_block])
        self.assertIn(
            "if (requestToken === guideActiveRequestToken)",
            followup[finally_block:],
        )
        self.assertIn("guideConversationHistory.pop();", followup[catch:finally_block])

    def test_safety_followup_is_fenced_after_json_and_before_publication(self):
        self.assertIn("var safetyRequestToken = guideActiveRequestToken;", self.safety)
        json_parse = self.safety.index("await res.json();")
        guard = "if (guideActiveRequestToken !== safetyRequestToken) return;"
        post_json = self.safety[json_parse:]
        self.assertIn(guard, post_json)
        self.assertLess(post_json.index(guard), post_json.index("hasAuthoritativeSafetyPayload"))
        catch = self.safety.index("catch (error)")
        finally_block = self.safety.index("finally")
        self.assertIn(guard, self.safety[catch:finally_block])
        self.assertIn(guard, self.safety[finally_block:])

    def test_delayed_safety_focus_callback_is_generation_owned(self):
        focus = function_body(self.safety_source, "setSafetyFollowupVisible")
        timer = focus.index("window.setTimeout(function ()")
        guard = focus.index("focusGeneration !== guideSafetyFlowGeneration", timer)
        focus_write = focus.index("input.focus();", timer)
        self.assertLess(timer, guard)
        self.assertLess(guard, focus_write)
        self.assertIn("wrapper.style.display === 'none'", focus[timer:focus_write])
        self.assertIn("!wrapper.isConnected", focus[timer:focus_write])

    def test_safety_card_animation_callback_is_generation_owned(self):
        show_card = function_body(self.safety_source, "showCard")
        animation = show_card.index("requestAnimationFrame(function()")
        guard = show_card.index("expectedGeneration !== guideSafetyFlowGeneration", animation)
        opacity_write = show_card.index("wrap.style.opacity='1';", animation)
        self.assertLess(animation, guard)
        self.assertLess(guard, opacity_write)
        self.assertIn("!wrap.isConnected", show_card[animation:opacity_write])
        self.assertIn("wrap.style.display === 'none'", show_card[animation:opacity_write])

    def test_country_resource_resolver_requires_explicit_confirmation_and_verified_selection(self):
        resolver = function_body(self.source, "resolveSafetyCountryResource")
        self.assertIn("user_confirmation: true", resolver)
        self.assertIn("selection.selection_status !== 'SELECTED'", resolver)
        self.assertIn("!String(primary.number || '').trim()", resolver)
        self.assertIn("guideSafetyCountryConfirmed = true;", resolver)

    def test_country_resolver_is_fenced_after_both_awaits_and_on_error_finally(self):
        resolver = function_body(self.source, "resolveSafetyCountryResource")
        guard = "if (guideActiveRequestToken !== token) return;"
        fetch_await = resolver.index("await fetch(")
        first_guard = resolver.index(guard, fetch_await)
        json_await = resolver.index("await response.json();", first_guard)
        second_guard = resolver.index(guard, json_await)
        selection = resolver.index("var selection =", json_await)
        self.assertLess(fetch_await, first_guard)
        self.assertLess(first_guard, json_await)
        self.assertLess(json_await, second_guard)
        self.assertLess(second_guard, selection)
        catch = resolver.index("catch (error)")
        finally_block = resolver.index("finally")
        self.assertIn(guard, resolver[catch:finally_block])
        self.assertIn(guard, resolver[finally_block:])

    def test_declining_locale_country_suggestion_does_not_reoffer_it(self):
        location_fields = function_body(self.source, "syncSafetyLocationFields")
        self.assertIn("!guideSafetyCountrySuggestionDeclined", location_fields)
        self.assertIn("guideSafetyCountrySuggestionDeclined = true;", location_fields)
        self.assertIn("guideSafetyCountrySuggestionDeclined = false;", self.reset)

    def test_reset_clears_country_lookup_state(self):
        self.assertIn("guideSafetyInferredCountry = '';", self.reset)
        self.assertIn("guideSafetyCountryConfirmed = false;", self.reset)
        self.assertIn("guideSafetyResourceLookupInFlight = false;", self.reset)

    def test_request_yield_for_paint_cannot_resume_with_stale_token(self):
        paint_wait = self.submit.index("requestAnimationFrame(resolve);")
        ownership_guard = self.submit.index(
            "if (guideActiveRequestToken !== requestToken) return;", paint_wait
        )
        shared_ui_write = self.submit.index("responseControls.style.display", paint_wait)
        network_call = self.submit.index("await fetchUSE(", paint_wait)
        self.assertLess(paint_wait, ownership_guard)
        self.assertLess(ownership_guard, shared_ui_write)
        self.assertLess(ownership_guard, network_call)


if __name__ == "__main__":
    unittest.main()
