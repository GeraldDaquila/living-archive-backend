# Two-Stage Approval Protocol — Initial Real-Record Test Cases

**Status:** Test plan / audit fixture only. This file does not grant approval, quality PASS, registry admission, or release authority.

## Purpose

Use two recently owner-approved Gold Star candidates to exercise the new two-stage process end to end. These are real candidate records, but their current evidence gaps must remain visible. Synthetic packets may test validator behavior; they must never be written into canonical registry records or presented as real approvals.

## Test cases

| Case | Registry record | Stage 1 test | Bake / Stage 2 test | Separate admission holds |
|---|---|---|---|---|
| TC-2813-01 | `general-guide-fear-identity-belonging-status-judgment-gold-standard-2026-12-10` | Verify owner approval is bound to exact candidate/registry artifact identity; do not infer family disposition from “elevate to gold star.” | Bake a pinned candidate, capture exact visitor query, route, response, build and evidence ID; require separate owner ACCEPT_OUTCOME against same identities. | User question-family review is still missing; independent criterion-level quality adjudication is still required by current admission audit. |
| TC-2813-02 | `general-guide-constitutional-reasoning-institutional-resilience-2026-12-08` | Verify recorded owner approval is tied to the exact proposed change and acceptance criteria. | Bake pinned candidate and capture actual visitor outcome; Stage 2 must accept or reject that exact build/evidence, not the earlier screenshot alone. | Independent criterion-level quality adjudication is missing. Existing question-family review and screenshot/provenance do not substitute for Stage 2 acceptance of a new baked candidate. |

## Required negative-path assertions

1. Stage 1 alone must not pass the Stage 2 gate.
2. A different code SHA, registry SHA, projection SHA, build ID, route, query, or evidence capture must invalidate a Stage 2 acceptance packet.
3. Missing Stage 2 decision must fail closed.
4. Missing owner family disposition or independent quality review must still fail registry admission even when both owner stages pass.
5. A synthetic complete packet may pass the packet validator as a **validator fixture only**; it must not alter either canonical record.
6. Re-baking after material changes requires renewed outcome acceptance.

## Completion evidence

For each case, report distinct states: Stage 1 evidence, bake identity, Stage 2 evidence/decision, family review, independent quality adjudication, registry preflight, CI, primary and mirror acceptance. Mark unknown or absent evidence as HOLD. Never fabricate owner or independent-review identities, dates, scores, or decisions.

## Current known status

Both records are useful test cases, not proof that the protocol has completed successfully. The fear/identity/belonging/status record lacks its separate user question-family disposition; the institutional-resilience record lacks independent criterion-level adjudication. Both remain admission HOLD until genuine evidence is supplied and validated.
