# Offline stewardship candidate structural audit

Run locally or in isolated QA:

```bash
python scripts/evaluate_stewardship_paternalism_candidate_offline.py
pytest -q tests/test_stewardship_paternalism_candidate_offline_eval.py
```

The evaluator reads the pre-registered 14-case suite and the inactive candidate record. It checks case/family counts, governance flags, candidate contribution on the eight transfer scenarios plus the original seed and two boundary cases, abstention from the three adjacent-domain negative controls, control-arm exclusion, and scenario review criteria.

It writes a JSON report to `artifacts/qa/stewardship_paternalism_offline_structural_eval.json`.

## Interpretation

This is a zero-cost structural/boundary audit only. It makes no provider calls, does not run visitor runtime, does not inject or activate the candidate, and has no production effect. It does not generate or compare model answers and therefore cannot establish semantic quality or adaptive-learning improvement.

The capture runner must enforce exact registered-query allowlisting before invoking the evaluation-only adapter. Actual answer-quality assessment still requires matched baseline/treatment answer capture and blind human review; paid provider capture remains separately gated and unauthorized by this audit.
