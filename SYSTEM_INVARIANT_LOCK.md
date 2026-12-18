# System Invariant Lock — Living Archive

**Status:** Proposed CI invariant gate. This document describes the required controls; it does not claim that branch protection has made this workflow a required check or that every release gate is currently passing.

## Non-negotiable invariants

1. **Protected USE core:** `use_core.py` must not change in an ordinary pull request. A change requires a separately authorized constitutional process and explicit steward approval.
2. **Canonical Gold Star authority:** Exact approved questions retain their frozen canonical answers. Deterministic Gold Star fallback remains authoritative; an LLM must not silently replace it. Gold Star promotion follows the two-stage approval process and requires actual visitor-facing evidence.
3. **Backend/frontend separation:** Backend repairs must not alter the WordPress Guide frontend, theme, templates, or published assets unless the steward explicitly authorizes that scope.
4. **Contract compatibility:** Producer/consumer contracts across the API boundary, adapters, specialist registry, Emergency Intelligence, and visitor payload must be versioned or explicitly compatibility-tested. A successful unit test against a mock is not proof that the real consumer accepts the payload.
5. **Safety boundary:** The deterministic safety state machine remains authoritative. Emergency Intelligence receives only its documented contract fields and values; resource presentation remains location-grounded and verification-gated. Failure to obtain a verified resource must not disable the local deterministic safety response.
6. **Evidence and provenance:** Claims, links, and resources must be evidence-grounded. Release identity must bind the source commit, build identity, service, and deployed fingerprint; a version string alone is not proof of provenance.
7. **Missing evidence is not success:** A skipped, queued, cancelled, timed-out, unavailable, or absent check is **UNVERIFIED**, never PASS.
8. **Primary/Mirror parity:** Where both services are in scope, verify actual runtime identity and visitor-facing behavior independently on Primary and USE2-Mirror.
9. **No deployment by implication:** CI success, mergeability, or a successful build does not authorize production deployment or Gold Star promotion.

## Required candidate/release evidence

- [ ] Candidate is based on the reviewed current `main` commit.
- [ ] Protected-core and committed-diff integrity checks pass.
- [ ] Relevant deterministic regression and contract tests pass on the exact candidate SHA.
- [ ] Real producer/consumer integration is exercised where a boundary changed; mocks alone are insufficient.
- [ ] Safety resource selection preserves explicit location, refusal, provenance, verification, and fail-safe behavior.
- [ ] Gold Star exact-match and equivalent-question behavior remain within the approved canonical contract.
- [ ] Actual visitor-facing output is captured for the affected journeys.
- [ ] Primary and Mirror source identity and critical journeys are independently verified when both are in scope.
- [ ] Steward completes the required approval stage before merge, deployment, or promotion.
- [ ] Any absent or inconclusive evidence remains UNVERIFIED and blocks release.

## Change protocol

1. Identify the owning component and authoritative live baseline.
2. Make the smallest structural change on a branch based on current `main`.
3. Add a regression that fails against the known defect and protects adjacent invariants.
4. Test the real consumer boundary when a cross-component contract changes.
5. Review the exact candidate commit and all relevant CI results.
6. Obtain the required steward approval.
7. Merge and deploy only after the release gates are satisfied.
8. Verify deployed source identity and visitor-facing behavior on each affected service.

## Gate activation note

The workflow in `.github/workflows/system-invariant-lock.yml` runs on pull requests. Repository branch-protection settings must separately mark the check as required before it can be described as a merge-blocking control. Until that is verified, report it as an active workflow check but not as an enforced branch-protection rule.

## Release posture

Release posture is determined by current candidate evidence and explicit steward approval. Do not carry forward stale dated blocker lists as though they describe the present system. If current evidence is missing, the posture is HOLD.
