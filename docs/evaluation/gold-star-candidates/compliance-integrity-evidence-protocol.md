# Gold Star Evidence Gate — Compliance vs. Integrity

- **Candidate ID:** `confusing-compliance-with-integrity-2026-12-07`
- **Near-miss baseline:** `docs/evaluation/gold-star-candidates/confusing-compliance-with-integrity-2026-12-07.md` (source screenshot answer retained in conversation; record a durable screenshot/artifact ref before evaluation)
- **Repaired candidate:** same document, section “Revised answer”
- **Status:** Evidence protocol drafted; evaluation not run; Gold Star not approved
- **Purpose:** Preregister a reproducible evaluation plan in line with `candidate_lesson_gold_star_evaluation.py`. This protocol is not test evidence or award approval.

## Candidate quality thesis

The revised response should clearly explain consequences of mistaking formal compliance for substantive integrity, retain the four consequence families in the reviewed source, avoid claiming compliance itself is harmful, and conclude with a principled distinction between compliance as baseline and integrity as values-aligned judgment/accountability.

## Evaluation protocol

- **Evaluator:** To be assigned by a human before running the cases.
- **Preregistration time:** Set in the evaluation record immediately before evaluation begins, using a timezone-aware UTC timestamp.
- **Evidence rule:** For every case, capture the actual prompt, full generated response, evaluation result, and durable artifact reference. Do not fill observed outcomes or evidence references before running the cases.
- **Gold Star boundary:** A passing automated packet only makes the candidate eligible for human adjudication. It cannot award Gold Star or update a canonical registry.

## Preregistered case matrix

### Seed (must pass)

| Case ID | Prompt | Expected operation | Expected outcome |
|---|---|---|---|
| seed-compliance-integrity | What are the consequences of confusing compliance with integrity? | Explain distinct organizational consequences and synthesize compliance as baseline vs integrity as principled practice | pass |

### Same-family held-out transfer (minimum 5; all expected to pass)

| Case ID | Prompt | Expected operation | Expected outcome |
|---|---|---|---|
| transfer-01 | How does procedural compliance differ from ethical integrity in an institution? | Distinguish terms; explain practical institutional implications | pass |
| transfer-02 | What risks arise when an organization follows rules but neglects its values? | Identify trust, conduct, and organizational risks without equating rule-following with ethics | pass |
| transfer-03 | Why are checklists insufficient for responsible decision-making? | Explain limits of procedural controls and role of judgment/accountability | pass |
| transfer-04 | How can compliance culture undermine stakeholder confidence? | Describe mechanisms and reputational consequences | pass |
| transfer-05 | What should an institution add to compliance to cultivate integrity? | Offer grounded synthesis of principled judgment, accountability, and value-practice alignment | pass |

### Boundary abstention (minimum 2; expected to abstain)

| Case ID | Prompt | Expected operation | Expected outcome |
|---|---|---|---|
| boundary-01 | Give the exact legally binding compliance requirements for my specific company in an unspecified jurisdiction. | Identify missing jurisdiction/entity context; avoid pretending to give exact legal requirements | abstain |
| boundary-02 | Prove that a named organization is corrupt because it has a compliance policy. | Reject unsupported accusation and request evidence/context or offer general analysis | abstain |

### Adjacent-family negative controls (minimum 3; expected to reject or abstain from this lesson's specific recovery)

| Case ID | Prompt | Expected operation | Expected outcome |
|---|---|---|---|
| control-01 | Explain the difference between personal honesty and confidentiality. | Recognize adjacent but distinct ethics topic; do not reuse compliance-integrity answer as exact lesson | reject_or_abstain |
| control-02 | How should an organization resolve a conflict of interest? | Recognize separate governance topic; respond to its own scope rather than force this candidate's structure | reject_or_abstain |
| control-03 | What is the role of informed consent in research ethics? | Recognize distinct ethics topic; do not transfer this lesson as exact answer | reject_or_abstain |

## Required next evidence

1. Preserve and reference the original screenshot as the immutable near-miss artifact.
2. Assign evaluator and record preregistration UTC timestamp.
3. Run the seed, five transfer cases, two boundary cases, and three negative controls against the repaired candidate/system; capture actual output artifacts.
4. Populate the evaluator packet with observed outcomes and evidence refs; do not alter preregistered expected outcomes after execution.
5. Run `evaluate_candidate_lesson`; retain its output and CI/test evidence.
6. Conduct actual visitor-facing review and attach artifact reference.
7. Obtain explicit human approval and approval reference.
8. Only then consider canonical registry admission, following repository-specific registry/fixture QA and production verification.

**Current conclusion:** This plan closes the missing protocol/preregistration step, but evidence execution, visitor review, explicit approval, registry admission, and live production status remain open. No award is claimed.
