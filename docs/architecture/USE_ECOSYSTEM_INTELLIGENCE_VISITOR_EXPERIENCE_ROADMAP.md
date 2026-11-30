# USE Ecosystem Intelligence & Visitor Experience Roadmap

**Status:** Approved implementation roadmap; work proceeds sequentially through evidence-gated pull requests.  
**Approved by:** User, 2026-12-01  
**Primary objective:** Increasingly better visitor experience: more relevant, accurate, coherent, useful, reliable and responsive answers to questions the system has not previously encountered.  
**Production boundary:** Gerald's Workspace is primary. USE2-Mirror is secondary. `main.py` and production configuration remain protected during isolated implementation and testing. No production promotion is authorized by this roadmap alone.

## 1. Governing principle

**The visitor's question determines what is needed; Gold Stars contribute governed reasoning and performance evidence; providers supply qualified execution capability.**

USE must become better at answering unfamiliar questions, not merely accumulate or replay previous answers. Every change must demonstrate reusable visitor benefit and preserve subject-specific judgment, epistemic integrity, exact-query authority, privacy and response-time budgets.

## 2. Architectural separation

1. **Gold Star authority and evidence:** approved structural lessons, exact-query authorities, response-quality exemplars, historical references, pending candidates and diagnostics have distinct permissions.
2. **Query/task understanding:** visitor intent, domain, task, constraints, stakes and requested outcome determine applicable capabilities.
3. **Provider capability and operations:** task-specific quality, availability, latency, reliability, quota and cost inform execution routing. Provider identity does not confer intellectual authority.
4. **Composition and validation:** answer quality is independently evaluated against question-appropriate expectations; no universal response template is imposed.
5. **Effectiveness and learning:** retrieval, applicability, demonstrated application, outcome improvement, latency cost and regression risk are measured separately. Candidate creation never autonomously grants approval or runtime authority.

## 3. Pareto implementation sequence

Work one work package at a time. Close its acceptance gates before beginning the next package, except for independent production incidents that threaten visitor service.

| Order | Work package | Visitor benefit | Scope and completion evidence |
|---|---|---|---|
| P0 / WP1 | Gold Star authority taxonomy and runtime boundary | Prevent irrelevant, unauthorized or competing lessons from influencing answers | Reconcile canonical statuses, capabilities, exact-query authority, transfer review, exemplars, historical/pending/diagnostic records; prove allow/deny behavior in tests |
| P0 / WP2 | Gold Star retrieval precision and bounded application | More relevant reasoning with less prompt noise | Measure candidate precision, applicability, bounded selection, abstention and negative controls; no exemplar-answer leakage |
| P0 / WP3 | Provider capability and reliability qualification | Better task-specific answers and fewer failed/slow turns | Capability-specific quality evidence plus latency, availability, timeout, quota and cost; retain Provider Bank as sole authority |
| P1 / WP4 | Gold Star effectiveness ledger and causal evaluation | Keep only learning that measurably improves visitor outcomes | Connect retrieval → applicability → application → outcome; matched-pair and held-out evidence; record latency and regression burden |
| P1 / WP5 | Latency, memory and cost optimization | Faster, more predictable visitor responses | Precomputed/cached eligible index, bounded retrieval, asynchronous evaluation, measured cold/warm p50/p95, CPU/memory/token/provider-call budgets |
| P1 / WP6 | Cross-ecosystem quality lifecycle integration | Consistent quality across Guide, specialists and recovery paths | Shared contracts adapted to each route; no forced generic reasoning template; visitor-boundary and evidence integrity |
| P2 / WP7 | Observability, privacy-safe measurement and operational parity | Detect regressions and protect service continuity | Privacy-minimized telemetry, primary/mirror parity, deployment and browser-level acceptance, actionable dashboards/runbooks |

Priority is based on expected visitor benefit, breadth of impact, risk reduction and implementation leverage—not code volume or Gold Star count.

## 4. Work package sequencing and governance

- Maintain one master roadmap and one active WP issue/PR at a time.
- Each WP begins with a read-only baseline and an explicit change contract.
- Preserve approved registry records, IDs, exact responses, provenance and near-miss evidence unless separately authorized.
- Prefer shared structural corrections over query-specific patches.
- Add positive, near-neighbor, negative, abstention and held-out tests.
- Test in an isolated branch/test environment. Do not edit protected production `main.py` during experimentation.
- Use Gerald's Workspace as primary; USE2-Mirror is secondary and must not be treated as equivalent until a successful deployment and visitor acceptance are verified.
- Merge only after required tests and independent evidence pass. Deploy primary, verify exact commit and real visitor behavior, then verify secondary parity.
- Never claim live, gold-star, or release status based only on a commit, registry entry, mocked test, or workflow dispatch.

## 5. Universal visitor-experience acceptance criteria

Every work package must show that it:
1. Answers the visitor's actual question before optional navigation or follow-up.
2. Improves or protects relevance, correctness, coherence, completeness and practical usefulness.
3. Preserves uncertainty, provenance, safety and subject-specific distinctions.
4. Does not transfer exemplar answers, facts, examples, citations or doorways across unrelated questions.
5. Does not allow pending, diagnostic or historical-only records into live learning.
6. Does not add unbounded synchronous retrieval, adjudication, provider retries or queues.
7. Preserves existing approved benchmarks and negative controls.
8. Demonstrates no unacceptable latency, memory, cost or reliability regression.
9. Provides exact commit, test, deployment and visitor-acceptance evidence.

## 6. Measurement contract

Report quality and operational performance separately.

**Visitor outcome:** question-fit, correctness/grounding, completeness, task resolution, appropriate next step, visitor feedback where available, and performance on unfamiliar held-out questions.

**Operational outcome:** p50/p95 end-to-end latency, time to first response, retrieval overhead, provider calls, input/output tokens, cost, timeout/fallback rate, CPU, memory, and primary/secondary parity.

Do not optimize for longer sessions, clicks or repeated visits at the expense of answering the question. Do not claim causal improvement without an appropriate matched comparison.

## 7. Current baseline and known constraints (2026-12-01)

- Primary production was observed live on commit `c4583937c7277f0799f7897964a9d165b7ec52e8`; the live visitor smoke workflow passed two API cases.
- USE2-Mirror had a `build_failed` deployment attributed by Render to `pipeline_minutes_exhausted`; parity is not established.
- The latest smoke is not evidence that all CI or all release gates passed.
- Provider quota admission is process-local; shared health is advisory, not a globally atomic quota reservation.
- Shared embedding-model reuse and cached lesson vectors already exist; semantic warmup is opt-in. Preserve these safeguards.
- Current Gold Star governance already distinguishes approved runtime-transfer records from exact-only and response-quality exemplars. WP1 must reconcile and strengthen existing contracts, not replace them with a parallel taxonomy.
- No reliable Render HTTP latency time series was available during the baseline audit. Establish request-level measurements before asserting a latency improvement.

These are dated observations, not permanent claims. Refresh them at each release.

## 8. Work package completion record

Update this section only with verified evidence.

| WP | Status | Evidence |
|---|---|---|
| WP1 | Ready to execute | Issue and implementation brief linked from the tracking issue |
| WP2–WP7 | Not started | Blocked on preceding WP acceptance |

## 9. Change control

This roadmap governs sequencing and acceptance, but does not itself change runtime authority, activate new Gold Stars, authorize provider changes, or authorize production deployment. Individual changes require reviewed code, passing tests, and a verified release path.
