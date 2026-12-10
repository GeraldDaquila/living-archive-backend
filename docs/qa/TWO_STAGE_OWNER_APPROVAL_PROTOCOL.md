# Two-Stage Owner Approval and Visitor-Outcome Acceptance Protocol

**Status:** Candidate/release gate contract. Stage 1 authorizes isolated candidate bake; Stage 2 is a post-bake release/admission gate. This branch is not production authority until reviewed, validated, and merged.
**Owner:** Gerald Daquila
**Scope:** Codebase changes, visitor-facing behavior changes, Gold Star candidate preparation/elevation, registry admission, and production release.

## Governing principle

Approval of an intended change is not approval of its realized behavior. The owner must approve twice, at two distinct evidence points:

1. **Stage 1 — Change authorization:** Review the proposed code/registry change, rationale, scope, expected behavior, risks, and acceptance criteria. Owner approval authorizes implementation and baking into an isolated candidate; it does not authorize Gold Star registration, merge to `main`, or production release.
2. **Stage 2 — Baked visitor-outcome acceptance:** After implementation is baked into a pinned, testable build, review actual visitor-facing behavior and evidence from that exact build. Owner acceptance confirms that the approved intent is realized in the experience. Only after this acceptance may the change proceed to the separately governed registry/main admission gate.

A rejection or requested revision at either stage returns the work to the appropriate earlier state. Stage 2 approval cannot be inferred from Stage 1, automated CI, internal evaluator scores, a screenshot of a different build, or assistant assertion.

## Workflow states

`PROPOSED` → `OWNER_CHANGE_APPROVED` → `BAKED_CANDIDATE` → `OWNER_OUTCOME_ACCEPTED` → `ADMISSION_PREFLIGHT_PASS` → `REGISTERED_ON_MAIN` → `PRODUCTION_ACCEPTED`

**Gate split:** Stage 1 plus ordinary candidate safety/CI gates may proceed to isolated bake. The registry question-family audit must not demand Stage 2, bake evidence, or post-bake owner acceptance. Stage 2 is validated only after the candidate is actually deployed and evidence is captured; it gates registry/main admission and release. Independent quality adjudication and question-family disposition remain separate controls and may be prepared in parallel, but must not block creating the candidate evidence needed for Stage 2.

Any state may enter `HOLD` when evidence is missing, contradictory, stale, or fails a required gate. No skipped states, implied approvals, or retroactive evidence.

## Stage 1 — Owner change authorization

Present one review packet containing:

- change identifier and exact base/head commit or registry record version;
- proposed diff / candidate answer, with source and provenance;
- problem being addressed and reason for change;
- intended visitor-visible behavior and explicit acceptance criteria;
- scope boundaries, non-goals, authority implications, risks, and rollback plan;
- automated tests planned and any human-review requirements still outstanding.

Record an explicit owner decision (`APPROVE_CHANGE`, `REVISE`, or `REJECT`), reviewer identity, timestamp, and approved artifact identity. Approval is bound to that exact artifact; any material change invalidates it and requires renewed Stage 1 review.

## Bake and verification boundary

After Stage 1 approval, implement only the authorized change in a non-production candidate. Run relevant tests and bake/deploy it to the designated validation environment. Pin and report:

- application/code commit and build/deployment identity;
- canonical Gold Star registry commit and generated projection identity, where applicable;
- primary and USE2-Mirror environment identity, if both are part of the acceptance scope;
- exact visitor query, route, configuration, response, and evidence capture;
- test results, known limitations, and any drift between environments.

Baking is an implementation/evidence step, not owner approval or production release.

## Stage 2 — Owner visitor-outcome acceptance

Present the real visitor-facing result from the pinned baked candidate—not a mock, local-only rendering, stale screenshot, or unbaked answer. Include the exact query and route, displayed response, relevant UI/context, and evidence capture.

The owner explicitly decides `ACCEPT_OUTCOME`, `REVISE`, or `REJECT`. Acceptance confirms that the actual visitor outcome meets the Stage 1 criteria and is bound to the pinned build, registry, environment, and evidence. A changed commit, registry record, prompt/configuration, route, or visitor outcome requires re-bake and renewed Stage 2 review.

## Gold Star elevation: additional non-substitutable controls

Gold Star elevation follows the same two owner stages:

- **Stage 1:** Owner reviews and approves the proposed Gold Star candidate, exact answer, query scope, provenance, intended capability/authority, classification, and registry change. This is approval to prepare and bake the candidate only.
- **Bake:** Candidate code and registry projection are built and served in the validation environment with exact-query scope and authority boundaries intact.
- **Stage 2:** Owner reviews the actual visitor-facing result and evidence from that baked candidate, then accepts or rejects the outcome.
- **Registry admission:** Stage 1 authorizes isolated candidate bake and real visitor-output capture. Stage 2 is recorded after that bake and gates Gold Star registry admission/main registration, subject to every existing validator, provenance, family-review, independent quality-adjudication, CI, and preflight requirement. Candidate-preparation validators must not require Stage 2 or the final admission packet.

Owner approval does not fabricate or replace independent quality adjudication. Independent review is a separate evidence gate when required. A record must not be marked approved, elevated, assigned authority, or admitted merely because one of the two owner approvals occurred.

## Main-branch and production release gate

Registration/merge to `main` requires all of the following:

- Stage 1 and Stage 2 owner approvals recorded against matching artifact identities;
- candidate baked and visitor-outcome evidence complete and reproducible;
- canonical registry/projection parity and exact-query authority checks pass;
- all owner question-family dispositions and independent quality reviews required by policy are present and genuine;
- full required CI and admission preflight pass;
- primary and USE2-Mirror acceptance completed and pinned when required by release policy;
- release decision and rollback path recorded.

If any requirement is unmet, remain on the candidate branch and report the precise hold. Never represent candidate approval as live production status.

## Audit record / suggested fields

`approval_protocol_version`, `change_id`, `stage`, `owner_decision`, `owner_reviewer`, `decision_timestamp`, `approved_artifact_sha`, `baked_application_sha`, `registry_source_sha`, `projection_sha`, `environment`, `visitor_query`, `visitor_route`, `evidence_uri_or_capture_id`, `acceptance_criteria`, `outcome_notes`, `ci_run_ids`, `independent_review_refs`, `admission_preflight`, `release_status`.

## Non-negotiable separation

- Change approval ≠ visitor-outcome acceptance.
- Visitor-outcome acceptance ≠ independent quality adjudication.
- Gold Star candidate approval ≠ Gold Star registry admission.
- Registry admission ≠ merge/deploy.
- CI green ≠ owner acceptance.
- A screenshot/evidence item is valid only for the exact pinned build and environment it demonstrates.
