# WP2 Gold Star retrieval baseline — 2026-12-01

**Status:** Read-only baseline captured; no retrieval, registry, provider, or visitor-runtime code changed.

## Evidence identity

- Latest workflow: [WP2 Gold Star retrieval baseline #46546652123](https://github.com/GeraldDaquila/living-archive-backend/actions/runs/46546652123)
- Repeat measurements: [#46546104542](https://github.com/GeraldDaquila/living-archive-backend/actions/runs/46546104542) and [#46545653136](https://github.com/GeraldDaquila/living-archive-backend/actions/runs/46545653136)
- Artifact: `wp2-gold-star-retrieval-baseline`
- Latest application commit (GitHub PR merge ref): `4041afcd0989b6fe552ddab80989b7d275627ed4`
- Latest PR head: `8ed3a3923e92e77693d487e86388c8d0d7c99594`
- Latest PR base: `2d0250c7f371fa854b49e04c7b9897d3d463b19b`
- Canonical registry SHA-256: `595a6257e0ebdcdcad564dfb9be34c5c405f5d5bd6bf65e6fb5cb1f93201c273`
- Registry status: `RECOVERY_IN_PROGRESS`

The artifact is reproducible from the canonical registry and fixed QA query cohort. The PR merge ref is the tested application snapshot; the PR head and base are recorded separately. Three runs preserved the same cohort metrics and similar memory high-water readings; index-build and query-sweep times varied materially between runner samples, so report them as ranges rather than production budgets.

## Current retrieval population and controls

| Measure | Baseline |
|---|---:|
| Canonical registry records | 245 |
| Approved Gold Stars | 204 |
| Runtime-transfer lessons | 139 |
| Exact-only records | 1 |
| Response-quality exemplars | 63 |
| Semantic index source/vector records | 204 |
| Non-runtime metadata vectors in index | 65 |
| Ordinary candidate limit | 3 |
| Governed policy candidate limit | 4 |

The semantic index embeds approved lesson metadata (query, theme, reasoning family, variants), not exemplar answer text. It currently materializes metadata vectors for all 204 approved records even though general structural transfer has 139 runtime-transfer lessons. The 65 additional vectors are non-runtime metadata; they do not become eligible merely by being embedded.

Existing selector thresholds:
- Lexical: at least 2 shared signature terms, at least 0.20 coverage, combined score at least 0.50.
- Semantic: cosine score at least 0.65, combined score at least 0.50, subject anchor required, ambiguity margin 0.025.
- Semantic recovery runs only after lexical abstention.
- Exact match remains exclusive.
- Provider adjudication must select the smallest sufficient set, combine only distinct necessary operations, or reject all.

## Fixed-cohort retrieval results

The baseline uses five positive paraphrase probes and five negative/near-domain boundary controls. This is a small regression cohort, not a representative production visitor sample.

| Measure | Result |
|---|---:|
| Positive top-1 hits | 5 / 5 |
| Positive top-3 recall | 5 / 5 |
| Hard negative-boundary violations | 0 / 5 |
| Negative controls returning any candidates | 1 / 5 |
| Maximum candidates in this cohort | 3 |
| Maximum provider instruction contribution | 3,979 characters |
| p95 provider instruction contribution | 3,820 characters |

**Important candidate-noise case:** the unrelated personal question, “How should I decide whether to move to another city?”, receives three candidates, each scored 0.628:

1. `general-guide-ethical-tradeoff-2026-10`
2. `general-guide-gold-star-candidate-adjudication-2026-11-18`
3. `general-guide-gold-star-scope-governance-cross-domain-regression-2026-11-18`

The question's inquiry family is `unknown`. It does not violate the specific forbidden-lesson assertion, but the second and third candidates are Gold Star meta-governance lessons and appear out of scope for a personal relocation decision. The provider is asked to adjudicate them, but they still add approximately 3,820 characters of prompt guidance. This is a candidate-noise/applicability gap, not a retrieval recall failure.

The other four negative controls abstain. All ten cohort queries currently classify as `unknown`; positive retrieval succeeds through the existing signature/selector behavior, but the cohort shows that family classification does not provide a useful domain boundary for these questions.

## Semantic index cost and memory safety

Measured on a Linux GitHub Actions runner using `BAAI/bge-small-en-v1.5`:

| Measure | Result |
|---|---:|
| Model load time across three runs | 503–825 ms |
| Vector materialization time for 204 records across three runs | 5,236–11,820 ms |
| Process max-RSS before model | ~40,868–40,976 KiB |
| Process max-RSS after model load | ~344,928–345,848 KiB |
| Process max-RSS after index materialization | ~457,700–457,740 KiB |
| High-water RSS increase during model load | 303,996–304,872 KiB |
| Additional high-water RSS increase during index materialization | 111,876–112,772 KiB |
| Total high-water RSS increase | 416,748–416,832 KiB |

Cgroup memory counters were unavailable on the runner. These are process high-water RSS measurements on GitHub Actions, **not Render memory measurements**. They are nevertheless a strong reason not to enable the model/index blindly on a 512 MiB production service.

The benchmark explicitly materialized the index for measurement while setting `GOLD_STAR_SEMANTIC_WARMUP_ENABLED=0`; this is not evidence of production configuration.

### Production observation

Primary Render application logs on 2026-11-30 repeatedly recorded:
- `Gold Star semantic warmup disabled by safety gate; set GOLD_STAR_SEMANTIC_WARMUP_ENABLED=1 only after memory-safe validation`
- `Gold Star semantic warmup start blocked by safety gate`

This confirms that primary production was not warming the semantic index at those times. With a cold index and the gate closed, semantic fallback is unavailable; exact and lexical selection remain active. No attempt has been made to open the safety gate. The mirror log search returned no matching entries, so mirror semantic warmup state is not inferred from absence of logs.

## Latency and selector microbenchmark

The warm selector/contribution measurements cover the full ten-query cohort per sample on GitHub Actions, not a single visitor request:

| Measurement | p50 | p95 |
|---|---:|---:|
| Selector, ten-query sweep (two runs) | 47.2–79.6 ms | 48.4–80.2 ms |
| Active contribution, ten-query sweep (two runs) | 47.4–80.9 ms | 48.4–83.4 ms |

The existing lexical selector microbenchmark at the current 204-record registry size:

| Selector | p50 | p95 |
|---|---:|---:|
| Legacy | 1.187 ms | 1.224 ms |
| Indexed | 0.541 ms | 0.567 ms |

Across three runs, the current-size p50 speedup ranged from 2.12× to 2.20×. At 1,000 synthetic lessons, p50 speedup ranged from 2.96× to 3.03×. The indexed lexical selector is consistently materially faster than the legacy path. The indexed lexical path is already materially faster; the main WP2 opportunity is relevance and applicability, not premature micro-optimization of lexical matching.

The real-BGE target score was 0.7883 for the held-out institutional-rebranding positive and 0.6259 for the garden-rebranding near-domain negative. The negative remains below the 0.65 semantic floor and correctly abstains in the current test.

## WP2 conclusions and guardrails

1. **Do not enable semantic warmup in production yet.** The primary safety gate is functioning as designed. The measured runner RSS increase is too large to justify enabling it without Render-specific memory validation or a lower-memory execution design.
2. **Prioritize subject/domain anchoring for unknown-family queries.** The personal-relocation negative control receives two Gold Star meta-governance candidates. Improve the applicability boundary before widening semantic retrieval.
3. **Preserve the current lexical speedup.** No evidence justifies replacing the indexed lexical selector.
4. **Keep exact-only authority and response-quality exemplars outside structural semantic transfer.** Embedding metadata does not confer runtime authority.
5. **Expand the held-out cohort before changing thresholds.** Five positives and five negative controls are useful regression probes but too small to establish broad precision or causal visitor improvement.
6. **Measure retrieval, applicability, provider selection, and outcome separately.** The current baseline proves candidate presence and boundary behavior only; it does not prove that the provider selected the best lesson or that the visitor answer improved.

No production behavior is changed by this baseline.
