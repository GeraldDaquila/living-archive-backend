# Safety recovery integration audit — 2026-12-13

## Scope
Review the safety standalone branch against current production `main` before selectively recovering its visitor-facing safety work.

## Refs
- Production baseline: `main` at `918d9e65529ab41ceada3422007b7aa7f916d2a7`
- Safety source branch: `safety/standalone-deterministic-20261109` at `0fad5a2525014f56fcf5d2230d00eb480b14c972`
- Integration review branch: `integration/safety-recovery-main-20261213` (created from the production baseline; audit note only at this stage)

## Git comparison
The safety branch is diverged: 7 commits ahead and 3,698 commits behind current main. Its unique diff touches:
- `.github/workflows/safety-standalone-validation.yml`
- `safety_intelligence.py`
- `tests/test_safety_first_turn_resource_handoff.py`
- `wordpress/living-archive-guide-v489.247-response-integrity.js`

The final safety-branch commit adds browser locale/timezone hints to requests and derives a country display name from locale region data. It modifies the WordPress guide bundle in place. Because the branch is deeply behind production and the guide bundle is a large, live visitor-facing integration surface, wholesale merge/cherry-pick is not an acceptable recovery strategy without a fresh file-level and behavior-level reconciliation.

## Validation evidence
The source branch's “Standalone Deterministic Safety Validation” workflow run #30 succeeded: https://github.com/GeraldDaquila/living-archive-backend/actions/runs/42705253122

That workflow result is branch-local validation, not current-main integration evidence, not live Render verification, and not production acceptance. The browser safety reset/re-entry E2E on the newer PR #2858 head was previously reported failing; therefore release remains HOLD pending current-main integrated browser tests and live visitor-path acceptance.

## Recovery plan
1. Keep current `main` as the integration base; do not merge the stale branch wholesale.
2. Recover safety behavior as narrowly scoped patches, preserving current production controller/request-generation/reset fencing.
3. Reconcile the guide JS changes against current `main` and ensure location hints remain advisory only; never silently treat browser locale/timezone as verified physical location.
4. Add/adjust tests for explicit country confirmation, resource handoff, request reset/re-entry ownership, and negative cases where locale or timezone is absent/misleading.
5. Run CI on the integration branch, then controlled candidate deployment and live visitor-path acceptance. No production deploy or Render service change is authorized by this audit.

## Current disposition
Audit documentation committed to the main-based integration review branch. No safety source code transplanted yet. No PR merged, no Render service altered, and production remains unchanged. Release HOLD.

## Commit-level recovery review
Reviewed the branch's safety-flow commits individually. Candidate behavior worth recovering after current-main reconciliation:
- `425df900`: separate country-only emergency resource lookup from the free-text follow-up; first-turn location request is deferred so it does not block immediate safety response; country-specific lookup POST includes explicit country and confirmation fields.
- `f3251544`: adds source-string regression checks for that discrete country handoff and staged first-turn flow. These checks verify presence, not full browser behavior; stronger DOM/controller tests are needed.
- `3d2e2320`: adds a locale-derived country confirmation prompt before using inferred country. This is a useful consent pattern, but the fixed country-code map is limited and inference must remain tentative.
- `f801166e` / `be2077e5`: increase EI handoff timeout to 3 seconds; follow-up commit corrects malformed comment text. Need evaluate latency/fallback impact on current main before porting.
- `0fad5a25`: generalizes locale-region extraction and passes locale country/timezone hints to requests; browser hints are not verified location and must never bypass confirmation.

## Risks identified in source patches
- The standalone resource resolver mutates shared safety flags and DOM after an async fetch; current-main request-generation/reset ownership checks must fence every completion and DOM write before integration.
- “Yes” country confirmation triggers resource resolution immediately; ensure double-submit, reset-during-fetch, stale response, and failed-resolution paths are covered.
- Existing branch tests are mostly source-presence assertions. They are insufficient for acceptance of a live emergency-support interaction.

Next step: compare the current-main guide JS and safety resolver contract to these exact patch regions, then implement only the compatible pieces with controller ownership fencing and browser tests. No production code ported in this pass.

## Current-main controller comparison (2026-12-13)
Inspected current-main guide JS blob `2f8d2d0037913b17081ffa1844a73d9717b63068` against safety branch blob `52f68d87e7a2fadbaae58b6793f3d63540f9fb14`.

- Current main already has the scoped Woody controller, safety interrupt renderer, country input/refusal checkbox, and request-sequence variables (`guideRequestSequence`, `guideActiveRequestToken`).
- Current main does not contain `guideSafetyDeferredLocation`, `guideSafetyInferredCountry`, `guideSafetyCountryConfirmed`, `inferSafetyCountry()`, `renderSafetyLocationConfirmation()`, or `resolveSafetyCountryResource()`.
- Current `renderSafetyResponse()` immediately shows the next safety question and then synchronizes location fields. Country is embedded in the follow-up card, not a separate lookup step.
- `syncSafetyLocationFields()` clears country/refusal state when location is no longer required. Any async lookup must preserve valid explicit location and fence all post-fetch writes.
- `resetGuideConversationHistory()` clears safety/conversation state but does not increment `guideActiveRequestToken` in inspected current-main code. This is a reset-fencing gap to address before introducing an async lookup.
- Source-branch resolver posts to the public WP emergency resolver and expects `payload.selection.primary.number` plus verification metadata. Endpoint contract must be verified before porting.

## Integration decision
Do not transplant the resolver as-is. First make reset invalidate pending safety and ordinary responses, then add country lookup with a captured generation token checked after each await and before shared state/DOM writes. Required browser tests: delayed resolver + reset; delayed resolver + second interaction; no verified number/failure; location refusal; confirmed-country success; double submission. Source review only—no runtime test run in this pass.


## Browser acceptance target clarification (2026-12-13 continuation)

The existing PR #2858 browser harness was inspected. Its fixture loads
`wordpress/living-archive-answer-doorway-standard/assets/guide-controller-v489.335.js`
and waits for the v489.335 controller marker. It does **not** load or exercise the
integration branch's
`wordpress/living-archive-guide-v489.247-response-integrity.js`
controller, so its result cannot establish acceptance of this branch's request-token
fencing.

The exact current-main v489.247 bundle is an outer scoped-controller wrapper around
the Woody guide controller. The canonical fixture markup is
`wordpress/guide/woody-snippet-76926-universal.html`; its actual entry points are
`#archive-search-form`, `#archive-submit-btn`, and
`.archive-stage-wrapper[data-guide-instance="woody"]`. The ordinary response
surface is `#archive-response-text`, and reset is the scoped
`.reset-btn` handled by `handleResponseControl()` / `resetArchiveSearch()`.

Acceptance gap remains: no browser test currently proves that a delayed `/api/query`
response completing after an actual reset leaves the reset UI unchanged, or that a
subsequent fresh query renders normally, against the exact v489.247 controller.
The static ownership-contract workflow passed on the corrected source-contract commit,
but remains static-only. Next bounded task is to build a Playwright harness against
that exact bundle and fixture, mock a held response body, perform real submit/reset
interactions, then assert stale response suppression and fresh-query success. Do not
treat PR #2858 as evidence for this controller. Release HOLD.


## Reset reachability / test realism review (2026-12-13)

Inspection of the exact v489.247 bundle and canonical Woody snippet identifies a test-design constraint:

- Main query submission disables the Search button while awaiting the response.
- `#archive-response-controls` is hidden during the pending request and is only revealed on response render.
- Its `.reset-btn` is therefore not normally available to a visitor during the pending main-query window.
- `resetArchiveSearch()` calls `resetGuideConversationHistory()`, which invalidates the request token, but the currently exposed visitor control may not allow this reset to be triggered during that window.

A browser test that calls the reset function through a test-only hook can verify stale-response suppression after reset, but must be labelled controller-level lifecycle simulation—not a visitor-reachable reset E2E. A true visitor acceptance test requires either an accessible cancel/reset affordance during loading, or evidence of another visitor-reachable reset path that can interrupt the pending request. Do not introduce a test-only control into production markup or claim user-flow coverage from a direct function call.

Bounded next task: trace the real reset/control lifecycle and decide whether this is a product-level reachability gap or whether another genuine reset path exists; then test that path. If no visitor path exists, record that the request-token fencing is defense-in-depth for future interruption/new ownership, while current reset UI does not exercise it during pending fetch. Release HOLD pending the agreed browser/live gates.


## Visitor-reachable reset race found in ordinary follow-up (2026-12-13)

The lifecycle trace finds a genuine visitor-reachable reset path, but it is in the
ordinary conversation follow-up—not the initial main query:

1. An ordinary answer may end with a question; `renderOrdinaryFollowupPanel()`
   creates the visible `#archive-ordinary-followup` form.
2. The visitor can submit that form. `submitOrdinaryFollowup()` awaits
   `fetchUSE()` and `res.json()`.
3. The prior answer's `.reset-btn` in `#archive-response-controls` remains a visible
   reset control while this follow-up is pending.
4. `resetArchiveSearch()` invalidates `guideActiveRequestToken` and clears
   conversation/UI state, but `submitOrdinaryFollowup()` does not capture/check that
   token after either await or before publishing answer/history/recommendation/follow-up,
   error status, or its `finally` button state.
5. Consequently, a delayed ordinary follow-up may republish content after the visitor
   resets, or mutate stale detached controls and shared history after reset. This is a
   concrete candidate race in the exact v489.247 bundle, distinct from the initial-query
   reset scenario.

This is source-audit evidence of an unguarded async publication path; runtime impact is
not yet browser-tested. The next regression should use the canonical Woody fixture and
mock a delayed ordinary follow-up response, trigger the real visible reset control while
the response is pending, resolve the stale response, and assert reset UI/history remain
cleared. Then issue a fresh query and confirm the new response renders. Apply request
generation ownership to ordinary follow-up before claiming acceptance. Safety follow-up
also has reset-generation risk and should be separately evaluated, but prioritize the
ordinary path with the visitor-visible reset control. Release HOLD.


## Ordinary follow-up generation fence — static CI verified (2026-12-13)

The exact v489.247 ordinary follow-up now captures `guideActiveRequestToken`
at submission and checks ownership after both `fetchUSE()` and `res.json()`.
Stale errors cannot pop conversation history, and stale `finally` blocks cannot
release the current generation's in-flight lock or re-enable an old reply control.
Reset invalidates the token and releases the ordinary follow-up lock so a new
generation can submit without waiting for an obsolete request to settle.

Static contract added for the follow-up awaits, catch/finally fencing, and reset lock
release. GitHub Actions run **49041569267** completed successfully:
https://github.com/GeraldDaquila/living-archive-backend/actions/runs/49041569267

This is source-contract/static CI evidence only. No real-browser delayed-response test
has yet exercised the ordinary follow-up reset race; no live visitor-path acceptance
or production verification is implied. Release remains HOLD.


## Follow-up generation fencing — browser regressions verified (2026-12-13)

The integration candidate now fences both ordinary and safety follow-up async completions against the active request generation.

- Ordinary follow-up ownership guards capture the active token, check after fetch and JSON awaits, prevent stale catch/history mutation, and prevent stale finally/button/lock writes. Reset releases the ordinary follow-up lock for fresh interaction.
- Safety follow-up captures the active token and checks after JSON parsing; stale success cannot render safety or ordinary content, stale catch cannot pop current conversation history, and stale finally cannot mutate current button/lock/focus state.
- Exact v489.247 browser harness loads the canonical Woody fixture and controller, removes the fixture's external v489.335 script, mocks delayed /api/query, then resets and verifies stale result suppression plus fresh query success.
- Ordinary browser regression passed: run #49042989725.
- Safety browser regression passed: run #49042989758. In safety mode, the reset button is hidden; the harness dispatches click on the bound reset control programmatically to invoke its actual registered handler. This proves controller lifecycle fencing after reset, but not a visitor-reachable safety-mode reset affordance.
- Static ownership contract passed: run #49042989729.

These are candidate branch browser/static tests with mocked API responses. They do not establish live Render/provider/Pinecone behavior, production deployment acceptance, or end-to-end visitor reachability for reset while safety mode is active. Release remains HOLD pending live-path and correlated UI acceptance.


## Source-branch emergency country resolver async ownership audit (2026-12-13)

Reviewed the stale safety branch's `resolveSafetyCountryResource(countryInput, actionButton)` against the current integration controller's generation fencing. The resolver performs a direct POST to `/wp-json/living-archive/emergency/v1/resolve`, awaits the response and JSON, then mutates shared safety state (`guideSafetyCountry`, `guideSafetyLocationRequired`, `guideSafetyDeferredLocation`), resource DOM, location fields, and safety follow-up visibility. Its source-branch implementation does not capture a request-generation token or check ownership after either await. It also uses a captured action button for success/failure UI changes.

This is not safe to port unchanged: a reset or newer interaction during resolver latency could allow stale resource publication or stale button-state writes. Before recovering the country-confirmation/resource handoff, refactor it to use current-main generation ownership and guard every post-await shared-state/DOM publication, catch path, and finally/button state. Add browser cases for resolver delay + reset, delay + newer interaction, no verified number/failure, location refusal, confirmed country success, and double submission. The endpoint response contract (`selection.primary.number` plus verification metadata) still needs independent confirmation against the live WordPress resolver implementation; source-branch assumptions are not endpoint evidence. No resolver code ported in this audit step.


## Live WordPress Emergency Intelligence endpoint contract verified (2026-12-13)

Read the active WordPress plugin source through the read-only Cowboy file capability:
- `plugins/living-archive-emergency-intelligence/includes/class-lai-ei-api.php`
- `plugins/living-archive-emergency-intelligence/includes/class-lai-ei-engine.php`
- `plugins/living-archive-emergency-intelligence/includes/class-lai-ei-location-resolver.php`
- `plugins/living-archive-emergency-intelligence/includes/class-lai-ei-resource-selector.php`
- `plugins/living-archive-emergency-intelligence/includes/class-lai-ei-presenter.php`

Confirmed route: POST `/wp-json/living-archive/emergency/v1/resolve`. Request accepts required string `service_need`, optional string `safety_state`, and optional object `location`. The actual response is a nested engine object with `engine_version`, `registry_version`, `safety_state`, `service_need`, `location`, `selection`, and `presentation`.

For a selected resource, expected fields are `selection.selection_status === 'SELECTED'`, `selection.primary.number`, `selection.primary.display_name`, and presentation fields including `title`, `primary_action`, `actions`, `location_text`, and `supporting_text`. Unknown/refused location yields no primary resource and a fallback/LOCATION_REQUIRED presentation; registry selection filters for verified and active resources. Thus the old front-end assumption that response can simply expose `payload.selection.primary.number` is only valid after checking selection status and primary object. It must not render a call action for null/unselected primary.

The endpoint itself may enrich missing country using Cloudflare/IP-derived country. Its comments explicitly characterize inference as advisory; frontend must ask visitor to confirm before presenting a local resource. Resolver accepts `explicit_country`, `browser_country`, `ip_country`, `timezone_country`, `locale_country`, and `user_confirmation`; location confidence/status is returned in the nested `location` object. Do not treat inferred/IP/browser data as visitor-confirmed location without a separate confirmation step.

This source inspection resolves the response-contract blocker. Remaining work: build an isolated browser-tested country-confirmation/resolution path on the integration candidate, generation-fence every async state/DOM mutation, verify null/fallback/confirmed selections, and keep live visitor acceptance plus release HOLD as separate gates. No WP or Render changes made.


## Integration-controller recovery gap after endpoint contract verification

Compared the standalone safety branch country-resolver flow against the integration candidate controller at `wordpress/living-archive-guide-v489.247-response-integrity.js`. The integration candidate has a deterministic manual country entry/refusal UI via `syncSafetyLocationFields()`, but does not contain `guideSafetyCountryConfirmed`, `guideSafetyInferredCountry`, `renderSafetyLocationConfirmation()`, `inferSafetyCountry()`, or `resolveSafetyCountryResource()`. Therefore the standalone branch's inferred-country Yes/No and async local-resource resolution cannot be considered recovered by the current candidate.

The standalone resolver's endpoint use is now contract-verified against live WP plugin source, but its response handling still needs strict selection-state validation and generation fencing. The safe recovery should remain isolated: only offer advisory country suggestion where browser locale is available, explicitly confirm it, allow manual country entry/refusal, call the verified endpoint, and publish a local number only for `selection.selection_status === 'SELECTED'` with a non-empty `selection.primary.number`. After fetch and JSON awaits, check captured `guideActiveRequestToken` before any shared state, DOM, history, catch, or finally writes. Keep reset invalidation authoritative and button state scoped to that token.

No implementation ported in this pass because the integration controller lacks the standalone flow's UI and state seams; direct insertion risks wiring an inferred-country UX into a different safety-response lifecycle. Next step should be a deliberately scoped feature addition with explicit UI contract and dedicated Playwright tests, not a blind function copy. Release remains HOLD.


## Country-confirmed resource resolver candidate implementation

Commit `b9550ab29829d2a599e070c310f9e5c8c50dc1e4` adds an isolated country-resource resolver to the integration controller. When location is required and no visitor-provided country/refusal exists, it may offer the locale-region as a clearly labeled suggestion; it does not treat locale as verified location. Visitor confirmation is required before POSTing to the live EI resolve endpoint. Resolver validates `selection.selection_status === 'SELECTED'` and a non-empty `selection.primary.number` before presenting a call link.

The resolver checks `guideActiveRequestToken` after fetch and JSON awaits and before success/error/finally publication; reset clears the country lookup state. This is a candidate implementation, not yet runtime acceptance. Commit `5732850763cd3cdec2ea0ae49e5328ee52464756` adds static ownership/selection contract checks. Dedicated browser tests are still required for success, no-selection, HTTP/JSON error, delayed reset, a newer request, and double submit. Manual country entry currently continues through the existing safety follow-up API rather than triggering this direct local-resource lookup. Release remains HOLD.


## Confirmed-country resolver browser harness added (not yet CI-verified)

Added `QA/guide_safety_country_resource_browser.mjs` and workflow `.github/workflows/guide-safety-country-resource-browser.yml` (workflow commit `bd0a7ab5c9a5c7193fdda25f2aa3a140ca346eea`). The Playwright harness injects the exact v489.247 candidate controller and canonical Woody fixture, mocks the Guide safety interrupt and the EI resolve endpoint, confirms the locale suggestion, checks `user_confirmation: true` and explicit country in the resolver request, and asserts a selected verified resource and phone are rendered.

Review caught a UX loop: declining a locale suggestion caused the same locale to be inferred and offered again immediately. Fixed with a per-reset decline flag in `0992c8a6069dcd594e6d25aa05e233e96ff28b2e`; added static regression in `6f792aedb4b024459734b97d00b9f8ff66bc1b02`. This harness currently covers success only; delayed reset, no selection, error, and double-submit cases remain. GitHub Actions run discovery returned no run records for the latest workflow addition, so no CI/browser pass is claimed yet. Release remains HOLD.
