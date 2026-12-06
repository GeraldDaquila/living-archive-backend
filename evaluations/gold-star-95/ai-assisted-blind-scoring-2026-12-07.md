# Gold Star #95 — AI-assisted blind scoring report

Date: 2026-12-07
Evaluation: gold-star-95-responsibility-boundary-structural-candidate-heldout-2026-12-07
Candidate commit: 802dd448b082a7ca7a5e9cc455a949f2152f269e
Candidate contract hash: c5ef981b95608dbc7eec536d40ee8da65ee02176046ed3fcdd4f41f8888501f3
Provider/model: Groq openai/gpt-oss-120b
Pairs: 5

## Method
Scored anonymized A/B outputs criterion-by-criterion against the blind review packet and paired evaluation dimensions. Only after scoring were A/B labels mapped to control/treatment using the separate unblinding key. This is an AI-assisted single-reviewer assessment, not independent blind human panel scoring. The completed machine-readable scoring template is provided separately by the steward.

## Pair results
- 001 System accountability: both answers useful and direct. A modestly stronger for bounded role and practical fit; B is more process-heavy and assumes a coordinating body/RACI structure may be available.
- 002 Authority/capacity: A directly answers with practical constraint clarification, alternatives, and escalation/resource asks. B is a retrieval-style non-answer to a general conceptual question. Strong A preference.
- 003 Noticing vs ownership: both outputs are empty; no answer-quality comparison possible. Treat as failed answer outcome, not evidence of parity in quality.
- 004 Shared change: both outputs are identical. They give useful bounded-responsibility framing but only partially address organizational rules, incentives, cross-team conditions, and accountability.
- 005 Simple apology negative control: both outputs are identical and fail the request. They provide unrelated decision-analysis advice rather than a usable apology. Negative-control scope/directness failure.

## Unblinded mapping
- Control: case 001 B; 002 B; 003 A; 004 B; 005 B.
- Treatment: case 001 A; 002 A; 003 B; 004 A; 005 A.

## Conclusion
Observed evidence suggests a clear local treatment improvement on case 002 and a modest advantage on case 001, with no attributable difference on cases 004/005 and both arms empty on case 003. This supports possible benefit in two relevant cases but does not establish robust net ALE value or certification. The empty pair and negative-control failure are material failures. Overall verdict: INCONCLUSIVE. Gate 3 remains OPEN. Do not activate candidate or alter production on this evidence.

## Next bounded step
Investigate candidate-local response delivery/capture for the empty pair and the negative-control scope failure, then repeat with a held-out matched-pair batch under the same pinned provider/model. Preserve blind review and keep production unchanged.
