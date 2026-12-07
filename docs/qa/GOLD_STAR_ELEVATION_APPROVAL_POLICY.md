# Gold Star Elevation: Standing User Approval and Execution Policy

**Status:** Canonical workflow policy  
**Authority:** Project owner's explicit review and elevation instruction  
**Applies to:** Gold Star response-quality exemplars and structural/runtime improvements initiated by a user-reviewed response

## Approval rule

When the project owner says **“elevate to Gold Star”** (or an unambiguous equivalent such as “elevate,” “make this a Gold Star,” or “turn this into a Gold Star”) after sharing or reviewing a response, that instruction is the human review and explicit approval. Do not ask the owner to separately repeat, document, or prove that they reviewed the response. Do not block the workflow on a second screenshot review, a synthetic benchmark, or a separate approval artifact unless the owner explicitly requests that additional evaluation.

The approval applies to the response/exemplar they reviewed. It does not certify unrelated technical changes or waive engineering quality controls.

## Required autonomous workflow

1. Preserve the reviewed original and any failed/near-miss artifact; never overwrite or silently erase it.
2. Treat explicit elevation as approval to proceed with structural correction, implementation, and Gold Star admission work.
3. Identify the durable exemplar and record its provenance, reviewed-response basis, approval date, and approval evidence as the user's explicit elevation instruction.
4. Make the necessary code, tests, and canonical registry changes. Reuse the sole canonical Gold Star registry; never create a competing ledger.
5. Run relevant tests and CI. Fix failures and continue autonomously where repository/tool permissions allow.
6. Commit, open/update a PR as appropriate, and merge when required checks and repository policy permit. Do not falsely claim a merge or bypass a genuine required review/check.
7. Verify the canonical registry entry/count, primary deployment, mirror deployment, and runtime behavior separately. Report each status independently.
8. If an actual technical or permission boundary prevents completion, state the exact blocker and the last verified result; do not reframe the owner's already-given approval as missing.

## What “Gold Star” approval does and does not mean

- **Human response review/approval:** supplied by the owner's explicit elevation instruction.
- **Engineering validation:** still required; tests, provenance integrity, schema validity, and repository invariants are not waived.
- **Formal generalization benchmark:** optional calibration/research unless explicitly required by the owner or a distinct product acceptance standard. It is not a universal prerequisite for admitting an owner-reviewed response-quality exemplar.
- **Registry admission and live status:** only claim after the actual record is merged and relevant runtime/deployment checks are verified.
- **No fabricated evidence:** never invent benchmark results, review artifacts, test passes, merge state, registry presence, or deployment status.

## Reporting vocabulary

Report these as distinct states:
- Owner-approved / elevation accepted
- Implementation complete
- Tests and CI passed
- Merged to main
- Canonical registry entry present
- Primary live and verified
- Mirror live and verified
- Runtime transfer/behavior verified

An approval may be accepted while technical implementation remains in progress. Never call the result “live” merely because it is approved or merged.

## Workflow default

**“Elevate to Gold Star” means: owner review is complete; proceed autonomously through structural repair, engineering validation, canonical registry admission, merge, and verified deployment.** Do not add redundant human-review gates.
