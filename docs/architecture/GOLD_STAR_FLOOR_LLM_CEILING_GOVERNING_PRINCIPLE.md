# Governing Architecture: Gold Star + Deterministic Floor, LLM Provider Ceiling

**Status:** Governing architectural principle  
**Effective:** 2026-12-08  
**Applies to:** The Guide and future applications that adopt this response architecture  
**Continuity anchor:** This document is the durable repository-level reference for architectural decisions, implementation priorities, and future ChatGPT-assisted work. If conversational memory or project summaries conflict with repository state, consult this document and the current canonical code/registry.

## 1. Governing principle

The Guide's reliable answer architecture is:

**Established response floor = canonical Gold Star answer databank + deterministic fallback.**  
**Optional intelligence ceiling = LLM provider contribution above that floor.**

The Gold Star databank and deterministic fallback together form the system's dependable baseline answer capability. LLM providers are optional enhancement sources—not the foundation on which the visitor experience depends.

If a provider is unavailable, times out, returns malformed or unsuitable content, or cannot contribute meaningfully, the system should still deliver an appropriate floor response. Provider failure must not collapse the answer experience when the established floor can serve the question.

When a provider contributes successfully, it may enrich, extend, clarify, or answer questions that are novel, unique, emerging, or not yet categorized in the canonical databank. This is a bonus over the floor, not a prerequisite for baseline usefulness.

## 2. The floor

### Canonical Gold Star answer databank
- Approved Gold Star answers are durable, reviewed response assets.
- When an incoming question matches an approved exact-query authority, preserve and serve the canonical approved answer according to the registry's authority and matching rules.
- Do not casually paraphrase, replace, or weaken frozen approved answers in a way that breaks their approval or exact-answer contract.
- Registry integrity, authority, and answer fidelity are production requirements.

### Deterministic fallback
- When no applicable exact Gold Star authority is available, deterministic fallback provides the next reliable response path.
- It should produce a coherent, useful, bounded answer or a transparent limitation/abstention appropriate to the query and available evidence.
- It should avoid unsupported claims, false certainty, irrelevant Archive-only refusals, and uncontrolled provider-dependent behavior.
- The floor should remain testable, reproducible, and available independently of LLM provider success.

The floor is not a claim that every possible question already has a perfect canonical answer. It is the reliable baseline capability established by approved answers, deterministic routing/recovery, and bounded response behavior.

## 3. The ceiling: LLM providers as optional enhancement

Providers can contribute additional intelligence where their output adds value, especially for:
- novel or uncategorized questions and themes;
- unique phrasing or contextual combinations not yet represented in the Gold Star corpus;
- synthesis, explanation, clarification, or useful elaboration beyond a floor response;
- discovering candidate answers or insights that may later be reviewed for Gold Star elevation.

Provider output is not automatically superior to the floor simply because it is fluent or available. Provider contributions must pass the applicable relevance, evidence, safety, quality, and response-contract checks. A weak, invalid, unsafe, irrelevant, or ungrounded provider response must not displace a stronger floor response.

Where a provider contribution cannot be trusted or validated, retain or return to the floor.

## 4. Reliability and degradation contract

The implementation and E2E suite should establish the following behavior:

1. **Gold Star match:** the canonical approved answer is served according to its authority and exact-answer contract.
2. **No Gold Star match:** deterministic fallback supplies the established baseline response.
3. **Provider unavailable or timed out:** the floor remains functional; the visitor experience does not depend on provider recovery.
4. **Provider returns invalid or unsuitable output:** reject or contain that contribution and preserve the floor.
5. **Provider adds validated value:** allow the contribution as an enhancement without compromising answer safety, relevance, or established authority.
6. **Novel question:** provider may offer a useful response above the floor; any candidate Gold Star elevation is a separate governed review step.
7. **Cross-service consistency:** primary and mirror deployments uphold the same registry authority, fallback contract, and provider-degradation behavior.

These are architectural acceptance expectations. Each should be backed by current tests and production E2E evidence; this document alone does not certify implementation status.

## 5. Gold Star expansion as the primary capability-growth path

The canonical databank is an expanding institutional answer asset. Gold Star elevation improves the established floor in a durable, repeatable way.

The intended cycle is:

1. A question receives a floor response and, where appropriate, optional provider enrichment.
2. A promising novel answer or response is identified.
3. The candidate is reviewed against the established Gold Star quality and authority standards.
4. Only approved material is added to the canonical registry with required query, answer, metadata, and validation evidence.
5. Regression and live E2E tests verify exact authority, related-query behavior, unrelated-query separation, and cross-service consistency.
6. The new approved entry expands future baseline capability.

Provider discovery does not itself confer Gold Star authority. Human/approved governance and registry validation remain the elevation boundary.

## 6. Engineering priorities

From this principle onward, prioritize:

1. Hardening canonical Gold Star registry integrity, lookup, matching, serving, and exact-answer authority.
2. Hardening deterministic fallback quality, coherence, relevance, safety, and visitor-boundary behavior.
3. Ensuring provider failures, timeouts, malformed results, and low-quality contributions cannot damage the floor.
4. Validating provider enrichment as an optional ceiling, especially for novel or uncategorized themes.
5. Expanding Gold Star coverage through governed review and repeatable E2E validation.
6. Strengthening release confidence, production/mirror parity, observability, and launch readiness for The Guide, approaching its planned January 2027 launch.
7. Reusing this architecture in other applications only where the same floor/ceiling contract is appropriate.

Avoid speculative architecture expansion, parallel intelligence engines, and elaborate candidate/evaluation systems unless a concrete, bounded production need demonstrates that the work materially improves this architecture.

## 7. ALE and older exploratory PRs

Adaptive Learning Engine (ALE) and related candidate-gate, evaluation, provider-attribution, and experimental reasoning efforts have reached a diminishing-return point relative to their uncertain operational value.

They are not active governing architecture or default engineering priorities. Related PRs may be closed, retired, or superseded without deleting their historical record. Preserve them as reference material for possible future iterative evolution of specific tools, if a clearly justified need emerges.

Their historical existence must not be interpreted as a requirement to revive, integrate, or maintain those approaches in the current production architecture.

## 8. Decision rule for future work

Before proposing an architectural change, ask:

- Does it strengthen the canonical Gold Star floor?
- Does it improve deterministic fallback reliability, quality, or coherence?
- Does it make optional provider enhancement safer or more useful without making the floor dependent on it?
- Does it prove a specific production defect or meaningful user benefit?
- Can its success be verified with bounded tests and live E2E evidence?
- Is its return worth its implementation, maintenance, and operational complexity?

If the answer is no, defer or archive the proposal rather than expanding the active architecture.

## 9. Continuity and source of truth

This file is a durable continuity anchor for the project's governing architectural direction. Use it when resuming work across chats, assistants, sessions, or memory boundaries.

For current implementation truth, consult this document together with:
- the current main-branch code and configuration;
- the canonical Gold Star registry and its validation rules;
- the current QA/E2E workflows and their latest verified results;
- production and mirror deployment state.

Do not treat a chat summary, a closed PR, a historical experiment, or this principle document alone as proof that a runtime behavior is implemented or currently passing.

## Summary

**Gold Star databank + deterministic fallback = reliable established floor.**  
**LLM providers = optional ceiling that may add value above the floor.**  
**Gold Star approval and E2E hardening = the primary path for durable capability growth.**

This is the governing architecture for The Guide's hardening and launch preparation, and a reference model for appropriate future reuse.
