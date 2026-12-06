# ALE Readiness Model — Visitor Autonomy vs. Governed Adaptive Learning

**Status:** Steward-approved scope and terminology reference  
**Effective:** 2026-12-06  
**Repository:** `GeraldDaquila/living-archive-backend`  
**Related execution tracker:** [Issue #1850 — Gold Star Adaptive Engine Operational Validation and Learning Closure](https://github.com/GeraldDaquila/living-archive-backend/issues/1850)

## Purpose

This document is the durable reference for ALE's intended operating model and readiness assessment. Use it when planning work, reporting status, defining acceptance criteria, or resuming execution. It supersedes conversational shorthand where that shorthand could conflate live visitor autonomy with offline Gold Star certification.

## Core architecture: two distinct but connected tracks

### Track A — Visitor-facing ALE autonomous operational readiness

**Goal:** A visitor receives a consistently useful, safe, relevant, and appropriately calibrated response without human intervention in the live interaction.

The visitor-facing system may use an LLM, approved Gold Star-informed guidance, deterministic recovery, retrieval, or a combination of mechanisms. These are implementation paths—not visitor-facing quality tiers. The visitor experience must not depend on knowing which path produced the response.

Required properties:
- Autonomous end-to-end response delivery during ordinary live use.
- Response quality judged by visitor-facing outcomes: directness, factuality, relevance, clarity, usefulness, safety, respectful tone, and calibrated uncertainty.
- Provider failure, timeout, quota exhaustion, missing retrieval, or other recoverable faults lead to graceful bounded recovery rather than an avoidable dead end.
- Recovery paths remain truthful about source, certainty, Archive grounding, and limitations; deterministic recovery must not impersonate an LLM or claim Archive doctrine without authority.
- Internal traces, candidate adjudication, evaluation metadata, and certification state do not leak into visitor output.
- Quality and resilience are assessed across representative query families and real operational denominators, not inferred from a few successful examples.
- No human review, approval, or intervention is required during the live visitor response.

**Track A acceptance evidence:** representative live-path coverage; quality evaluation across query families; provider/recovery-path resilience tests; privacy and output-boundary tests; operational denominators and failure rates; and documented limitations. A single strong answer is a benchmark, not a cohort-level certification.

### Track B — Behind-the-scenes governed adaptive learning and Gold Star certification

**Goal:** ALE can support a controlled, evidence-based process that discovers potential lessons, captures evidence, evaluates candidate improvements, and safely incorporates only steward-approved Gold Stars.

This is a continuous enhancement and stewardship process. It is not a human-in-the-loop requirement for live visitor answers.

Required properties:
- Capture and observe potential learning opportunities from system operation without treating every visitor response as a lesson.
- Retrieve, select, adjudicate, and verify candidate guidance as distinct steps.
- Preserve evidence boundaries: retrieval is not selection; selection is not application; provider assertion is not proof; phrase/span presence is not semantic application; trace emission is not measured quality improvement.
- Independent review occurs only in the offline Gold Star elevation/certification process.
- Candidate lessons are reviewed, evaluated, approved, promoted into the governed registry, and then tested on held-out subsequent cases.
- Promotion is reversible or deprecatable if a lesson causes regressions.
- Demonstrate cumulative learning through measured held-out improvement and regression checks—not through architecture presence, successful-looking examples, or merged code alone.

**Track B acceptance evidence:** privacy-safe production observability; semantic application and final-answer retention review; matched blind adaptive/control evaluation; steward-approved promotion; held-out post-promotion results; regression/rollback evidence; exact commit, test, and deployment provenance.

## Relationship and sequencing

- Track A is the primary requirement for a dependable visitor-facing service.
- Track B improves the system over time and must not be mistaken for a prerequisite that inserts human review into live visitor interactions.
- The tracks share quality, safety, provenance, traceability, and resilience principles, but have separate scorecards, acceptance criteria, and certification claims.
- A system may be operationally autonomous while its cumulative learning remains uncertified.
- A system may have an integrated learning architecture while visitor-facing quality/resilience remains incompletely measured.
- Report status separately for each track; never collapse them into a single completion percentage unless a formally approved composite model defines the weighting and evidence.

## Claim discipline

Do not claim:
- “fully self-sustaining,” “self-healing,” “Gold Star-certified,” or “continually improving” without the relevant evidence;
- that offline reviewer activity occurs during visitor interactions;
- that deterministic recovery proves adaptive learning;
- that parity between residences proves response quality;
- that one or several high-quality answers prove consistent quality across ordinary traffic;
- that successful capture/workflow completion proves valid paired evaluation;
- that a merged change or passing test proves production deployment or quality improvement.

Use bounded statements such as “implemented,” “observed in this case,” “tested under fixture conditions,” “production-verified,” “reviewed,” or “certified,” according to the evidence actually obtained.

## Separate readiness scorecards

### A. ALE Autonomous Operational Readiness
1. Live visitor-path completion and latency/reliability.
2. Response quality across representative query families.
3. Provider and dependency resilience.
4. Recovery correctness, usefulness, and calibration.
5. Safety, privacy, provenance, and visitor-output boundary.
6. Quality consistency and operational denominators.
7. Monitoring, incident detection, and bounded self-recovery.

### B. ALE Adaptive Learning & Gold Star Certification
1. Opportunity capture and trace observability.
2. Candidate retrieval, selection, adjudication, and rejection integrity.
3. Semantic application and final-answer retention.
4. Matched blind treatment/control evaluation.
5. Independent offline review and steward approval.
6. Governed registry promotion and subsequent lesson exposure.
7. Held-out cumulative improvement, regression detection, and rollback.

Each item must be reported as **not assessed / designed / implemented / tested / production-observed / independently reviewed / certified** only where evidence supports that state. Include evidence links, sample sizes, case-family coverage, known limitations, and commit/deployment identities.

## Work-planning guardrail

Before a task is started, state which track and scorecard item it advances. Keep implementation bounded to that item. Do not reopen working infrastructure, redesign the architecture, or broaden the task unless the evidence shows a specific blocker and the change is necessary to resolve it.

## Current baseline reference

As of 2026-12-06, Issue #1850 records an integrated adaptive-guidance mechanism and ongoing offline operational/learning certification. Recent captures and qualitative reviews establish that strong answers can occur across LLM and deterministic recovery paths, but do not establish matched adaptive improvement or representative live quality consistency. Treat this as a historical baseline; update status only with new evidence.

## Canonical execution links

- [Issue #1850 — Gold Star Adaptive Engine Operational Validation and Learning Closure](https://github.com/GeraldDaquila/living-archive-backend/issues/1850)
- [PR #1874 — bounded deterministic conceptual recovery benchmark](https://github.com/GeraldDaquila/living-archive-backend/pull/1874)
