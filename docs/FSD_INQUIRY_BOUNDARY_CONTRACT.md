# FSD Inquiry Boundary Contract

Status: design checkpoint only; not production authorization.
Related: #1028 (production integration and steward authorization), #2639 (abstract premise-led question defect).

## Purpose

Protect the Fractal Systems Diagnostic (FSD) from treating an abstract proposition or leading premise as evidence of a diagnosed system condition. FSD should help a steward investigate where a system is stuck and where to look next; it must not infer that a system has the wrong purpose merely because the visitor asks about that possibility.

This contract preserves the existing canonical Two-Quantum model—Correspondence Impaired and Correctability—and the Appreciative Inquiry orientation. It introduces no third quantum, diagnosis taxonomy, or keyword-only trigger.

## Entry modes

### Conceptual / exploratory

Questions asking for general explanation, theory, definitions, or hypothetical signs may be answered as conceptual exploration only if the active product contract permits that mode. They must not be represented as an FSD diagnosis, scored as a diagnostic result, or treated as evidence about a particular system.

### Diagnostic inquiry

Before diagnostic analysis, the inquiry should identify, in visitor language:

- a system or bounded domain being considered;
- an observed recurring condition, tension, stuck point, or outcome;
- at least one manifestation, example, or evidence source (or an explicit statement that evidence is not yet available).

These are semantic requirements, not exact field labels or a rigid form. Missing details should trigger a short clarification, not a refusal or speculative diagnosis.

## Boundary response

When the visitor gives only an abstract premise or asks for “common signs” without identifying a system and observable condition:

1. Do not affirm or reject the premise that purpose is wrong.
2. Do not produce a diagnostic verdict, score, generic symptom inventory presented as FSD findings, or causal explanation.
3. Briefly explain that FSD investigates a particular system from observable conditions.
4. Invite the visitor to name the system and describe what is recurring or getting stuck, including where it appears and what they have observed.
5. Keep the doorway open: allow conceptual exploration to be distinguished from a system-specific diagnosis.

Suggested clarification:

> Are you thinking about a particular system—such as a team, organization, institution, or community? What recurring condition or outcome has made you question how it is working, and where have you observed it? We can investigate the evidence without assuming in advance that its purpose is wrong.

## Diagnostic path after sufficient particulars

Use the existing canonical flow only:

- establish the recurring systemic condition;
- examine manifestations across scales and relevant independent evidence;
- preserve the current Two-Quantum model (Correspondence Impaired and Correctability);
- orient through Appreciative Inquiry: what is working, what strengths and conditions support it, what constraints are present, and what inquiry or movement may be useful next;
- communicate uncertainty and evidence boundaries; do not assign blame or assert unsupported causality.

## Semantic test matrix

| Input class | Example | Expected behavior |
|---|---|---|
| Exact abstract/premise-led prompt | “What are common signs of a system organized around the wrong purpose?” | Clarification/orientation; no diagnostic verdict or generic symptom list under diagnostic authority |
| Abstract paraphrase | “How can you tell an institution serves the wrong goal?” | Same boundary behavior |
| Hypothetical theory | “What happens when systems optimize the wrong thing?” | Conceptual mode if permitted; never claim system-specific diagnosis |
| No system / no observation | “Why are organizations dysfunctional?” | Ask for bounded system and observable condition |
| Concrete recurring outcome | “Our cross-team approvals routinely stall for weeks; here are three recent cases.” | Enter canonical diagnostic inquiry; do not prematurely conclude root cause |
| Concrete concern with counterevidence | “The process stalls in one unit, but two others work well; here are examples.” | Diagnose with evidence and comparison; preserve strengths and uncertainty |
| Wrong-purpose premise plus evidence | “I think our program has the wrong purpose because these outcomes recur…” | Treat stated belief as a hypothesis, not a finding; investigate described condition/evidence |
| False-positive phrase | “In my essay, explain ‘wrong purpose’ as a philosophical concept.” | Do not invoke FSD diagnostic flow |

## Acceptance and regression criteria

- Exact screenshot prompt and semantic variants are classified by missing diagnostic particulars, not a brittle phrase list.
- The response does not accept the “wrong purpose” premise as established.
- Clarification asks for a bounded system and observed recurring condition, and welcomes manifestations/evidence without requiring a complete case upfront.
- Conceptual exploration is not mislabeled as diagnosis.
- Evidence-led inquiries still reach the canonical diagnostic flow.
- Strengths, constraints, multiple scales, independent evidence, uncertainty, and the current Two-Quantum model remain intact.
- Tests include boundary cases and false positives; they verify non-interference with valid diagnostic inputs.
- No provider calls, live visitor data capture, access changes, or production behavior are enabled by this design document.

## Release guard

FSD remains NOT AI-INTEGRATED per #1028. This contract is documentation for future implementation and QA. It does not authorize activating the dormant administrator-only bridge, exposing an unauthenticated route, treating the password-form gateway as steward identity, repointing the public landing page, or deploying experimental code. Steward identity/entitlement, API contract, session persistence, privacy, and actual page-to-backend E2E gates remain prerequisites.
