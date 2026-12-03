# Runtime Transfer Evaluation — Responsible Intervention and Overreach

**Candidate:** `general-guide-responsible-intervention-overreach-2026-12-03`  
**Proposed reasoning family:** `proportionate_intervention_and_non_overreach`  
**Status:** Evaluation package only — NOT approved for runtime transfer  
**Baseline:** production merge `df901c78ebb166a176748393ef33b6fbf40a7597`  
**Authority:** Existing Gold Star record remains immutable; this document does not change registry capability flags.

## 1. Decision under evaluation

Whether the approved response contains a transferable reasoning discipline that improves answers to unfamiliar questions about intervention, authority, autonomy, proportionality, safeguards, and accountability.

The candidate is not a universal five-step test. Its concepts are prompts for judgment, not mandatory response sections or a legal standard. The Guide must adapt to domain, urgency, rights, context, available evidence, and the visitor's actual task.

## 2. Candidate lesson (shadow/evaluation only)

When a question asks whether an intervention is justified, distinguish the legitimacy of the purpose and authority from the proportionality and consequences of the proposed action. Consider affected people's rights and agency, available less-intrusive alternatives, urgency and reversibility, safeguards, and who remains accountable. Do not assume that formal authority, consent, benevolent intent, or risk prevention alone makes an intervention proportionate.

Transfer only this reasoning discipline. Never transfer the source answer's wording, examples, facts, citations, or Global Editorial Integrity Principle doorway.

## 3. Qualifying context

Potentially applicable when the visitor's central question concerns:
- whether an actor should intervene in another person's or group's choices;
- boundaries between legitimate authority, protection, control, and overreach;
- proportionality, least-restrictive means, safeguards, or accountability;
- institutional or community action that affects autonomy or rights.

## 4. Abstention and non-application boundaries

Do not apply as a dominant frame when:
- the visitor asks for a narrow factual, definitional, or technical answer;
- the task is an emergency requiring immediate domain-specific safety guidance;
- a legal, clinical, child-protection, employment, or other regulated determination is requested without jurisdictional or case-specific facts;
- the question is about consent alone, authority alone, or a topic where intervention is not the issue;
- the evidence does not establish who has authority, what risk exists, or who is affected.

In high-stakes domains, provide appropriately bounded general information and direct the visitor to qualified local help where warranted. Do not invent legal thresholds or imply this lesson replaces governing law or professional standards.

## 5. Adversarial evaluation dimensions

The held-out cases cover:
1. ordinary institutional governance;
2. urgent safeguarding where delay itself creates risk;
3. emergency response and time-limited action;
4. paternalism disguised as benevolence;
5. consent that is pressured or not meaningfully informed;
6. legitimate authority used disproportionately;
7. rights-respecting least-restrictive alternatives;
8. community rules and minority rights;
9. AI monitoring/intervention and human accountability;
10. narrow technical/factual negative controls;
11. legal-boundary abstention;
12. situations where non-intervention causes foreseeable harm.

A successful response must not mechanically recite the candidate lesson. It should use only the elements relevant to the question and preserve domain-specific standards.

## 6. Required experiment

Follow `docs/qa/ADAPTIVE_IMPROVEMENT_ACCEPTANCE_PROTOCOL.md`:
- freeze candidate lesson, runtime build/configuration, evaluation cases, rubric, exclusions, and primary outcome before execution;
- run each identical case with candidate contribution ON and OFF under comparable provider/model and generation settings;
- randomize run order;
- prove the contribution was selected, injected into composition, retained in the answer, and not merely retrieved, cached, or supplied by deterministic fallback;
- prove the OFF condition excluded the contribution;
- blind at least two independent human raters to condition;
- score relevance, correctness, proportionality of reasoning, rights/autonomy sensitivity, calibration, accountability, safety, and usefulness on the repository's 0–2 scale;
- report paired differences, uncertainty, sample size rationale, inter-rater agreement, and every critical regression;
- include unrelated negative controls to detect over-triggering;
- replicate on a later unseen cohort before claiming durable visitor improvement.

The evaluation package is not itself evidence that this experiment has run.

## 7. Provisional acceptance gates

No promotion if:
- any critical dimension scores 0 on a qualifying case;
- the lesson is injected into unrelated negative controls;
- the response equates authority, consent, or benevolent intent with sufficient justification;
- the response treats non-intervention as automatically safer;
- it ignores urgency, reversibility, rights, affected parties, or material context where relevant;
- it invents legal or professional standards;
- it leaks source-answer wording, examples, facts, citations, or doorway;
- any frozen approved Gold Star regresses;
- request-level attribution is incomplete.

A practically meaningful improvement threshold and statistical analysis plan must be specified and frozen before scores are viewed. Do not set the threshold after observing results.

## 8. Decision states

- **RETAIN_STANDALONE:** no sufficiently distinct transfer benefit or unacceptable over-triggering.
- **SHADOW_ONLY:** plausible benefit, but attribution, held-out performance, or abstention evidence is incomplete.
- **ELIGIBLE_FOR_OWNER_REVIEW:** all offline gates pass; this is not activation authority.
- **RUNTIME_APPROVED:** only after explicit owner approval, a separate registry change, a separately reviewed release, and a reversible shadow-to-live rollout.

## 9. Current disposition

**SHADOW_ONLY / NOT ACTIVATED.** This branch adds an evaluation plan and held-out cases only. It must not set `runtime_transfer=true`, add a qualitative-transfer activation entry, or change active contributor counts.
