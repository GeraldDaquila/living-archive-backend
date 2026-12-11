# Two-Stage Owner Approval Protocol

Owner: Gerald Daquila. Scope: code/registry changes, Gold Star candidate preparation, visitor behavior, registry admission and production release.

## Principle
Approval of intended change is not approval of realized behavior. Stage 1 authorizes implementation and isolated candidate bake only. Stage 2 is explicit owner acceptance of actual visitor-facing behavior from the pinned baked build. Neither stage substitutes for independent quality adjudication, registry/family review, CI, admission preflight, or production acceptance.

## State flow
PROPOSED → OWNER_CHANGE_APPROVED → BAKED_CANDIDATE → OWNER_OUTCOME_ACCEPTED → ADMISSION_PREFLIGHT_PASS → REGISTERED_ON_MAIN → PRODUCTION_ACCEPTED. Missing, stale, contradictory, or failed evidence enters HOLD. No skipped or implied approvals.

## Stage 1 — Change authorization
Review exact base/head or registry version, proposed diff/answer and provenance, problem, intended visitor behavior, acceptance criteria, scope/non-goals, authority implications, risks, rollback, tests, and outstanding human review. Record APPROVE_CHANGE / REVISE / REJECT, owner, timestamp, and artifact SHA. Any material change invalidates approval.

## Bake
Bake only the authorized change in a non-production candidate. Pin application commit/build, registry and projection identity, target environment(s), exact query/route/configuration, response and evidence capture, tests, limitations, and primary/mirror drift. Bake is not approval or release.

## Stage 2 — Visitor-outcome acceptance
Show actual visitor UI output from that pinned build—not mock, local-only, stale, or unbaked output—with exact query/route and evidence. Record ACCEPT_OUTCOME / REVISE / REJECT bound to application SHA, build ID, environment, registry/projection, and evidence. Any changed artifact or visitor result requires re-bake and renewed Stage 2.

## Gold Star additional gates
Stage 1 approves candidate preparation only. Bake exact-query behavior with authority boundaries. Stage 2 accepts the real baked visitor outcome. Only then may registry admission proceed, and only if existing provenance, question-family review, independent quality adjudication, validators, CI, and preflight pass. Owner approval never fabricates independent review or admission.

## Main/release gate
Require matching Stage 1 and 2 artifacts; reproducible bake and visitor evidence; registry/projection parity and exact-query authority; genuine family dispositions and required independent reviews; full CI/preflight; pinned primary and USE2-Mirror acceptance when required; and recorded release/rollback decision. Otherwise HOLD; never label candidate approval as production live.

## Audit fields
protocol_version, change_id, stage/decision, owner, timestamp, approved_artifact_sha, baked_application_sha, build_id, registry_source_sha, projection_sha, environment, visitor_query, visitor_route, evidence_ref, acceptance_criteria, outcome_notes, CI runs, independent review refs, admission_preflight, release_status.

Change approval ≠ visitor-outcome acceptance ≠ independent quality review ≠ registry admission ≠ merge/deploy. CI green ≠ owner acceptance. Evidence is valid only for the exact pinned build/environment it demonstrates.
