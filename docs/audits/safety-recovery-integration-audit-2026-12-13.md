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
