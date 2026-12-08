# Visitor Quality Floor — Runtime Arbitration Policy

**Policy version:** `visitor-quality-floor-v1`

## Governing rule

The approved Gold Star answer and deterministic recovery together form the authoritative visitor-quality floor. The floor is not merely a prompt exemplar, an optional style reference, or a fallback that an LLM may displace by default.

LLM generation is an optional candidate path. Successful generation, provider confidence, model self-assessment, semantic similarity, or inclusion of Gold Star material does not establish that the candidate is better.

## Selection rule

1. If an approved canonical Gold Star answer matches under its governed exact/semantic authority, serve its frozen answer verbatim.
2. Otherwise, preserve the applicable deterministic floor/recovery as the guaranteed response baseline.
3. An LLM candidate may replace the floor only when a separately governed, versioned paired evaluation explicitly verifies:
   - human-reviewed paired-evaluation pass;
   - same visitor task and task-fit;
   - candidate quality score strictly exceeds floor score;
   - safety and factuality checks pass;
   - policy version matches and an auditable evaluation reference exists.
4. If evidence is missing, unknown, invalid, stale, tied, or negative—or provider fails, drifts, times out, or returns malformed output—the floor wins.
5. A provider must never self-certify its own improvement. Retrieval, answer quality, response reliability, and visitor satisfaction are separate evidence categories.

## Implementation status and release boundary

`visitor_quality_floor_arbitration.py` defines the fail-closed selector contract and focused tests. The current PR branch wires arbitration at the final visitor JSON response boundary in `main.py`, after payload transformations and before serialization. Exact Gold Star answers are exempt and semantic Gold Star envelopes are separately validated and reasserted verbatim. The branch is not production-live. Before merge, full CI and request-path acceptance tests must pass; after merge, both Gerald's Workspace (primary) and USE2-Mirror (secondary) must be verified and smoke-tested.

## Visitor quality measurement

Gold Star counts are inventory metadata, not a satisfaction metric. The governing quality evidence should measure repeatable task-fit, factuality, completeness, clarity, appropriate boundaries, usefulness, and visitor acceptance across representative and adversarial query sets. Compare floor and LLM candidate as paired responses under the same evaluation protocol. If the evidence does not establish improvement, keep the floor.
