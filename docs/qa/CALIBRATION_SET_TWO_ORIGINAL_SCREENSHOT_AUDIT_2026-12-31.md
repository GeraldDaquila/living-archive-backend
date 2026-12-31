# Calibration Set 2 — Original Screenshot Audit

**Review date:** 2026-12-31  
**Source capture date:** 2026-12-25  
**Status:** Stage 1 repair record; not Gold Star admission  
**Canonical test input:** `tests/fixtures/general-guide-calibration-set-two-gold-stars-2026-12-25.json`

## Purpose

Preserve the original visitor-facing near-misses, bind them to their exact screenshot bytes, and distinguish those observations from the rebuilt candidate answers. The screenshots are historical evidence. They are not replaced by deterministic recovery text or by the candidate responses in the fixture.

## Screenshot integrity

All seven original Library image files were materialized as raw bytes and independently SHA-256 hashed on 2026-12-31. Each computed digest matched the corresponding `screenshot_sha256` in the fixture.

| Question | Screenshot | Integrity | Original visitor outcome |
|---|---|---|---|
| Q1 | `image(20261225-015931).webp` | PASS | Generic failure: the Guide could not provide an answer meeting its response standards. |
| Q2 | `image(20261225-015944).webp` | PASS | Incomplete response: announced distinctions but asked the visitor to continue for the missing explanation. |
| Q3 | `image(20261225-020002).webp` | PASS | Relevant measurement answer with observable indicators; needs stronger distinction between design, implementation, and demonstrated effectiveness. |
| Q4 | `image(20261225-020012).webp` | PASS | Partial values-conflict answer; did not adequately establish anti-capture safeguards, independent review, protected dissent, or remedies. |
| Q5 | `image(20261225-020024).webp` | PASS | Subject mismatch: answered with a generic organizational ethics/accountability protocol rather than a regenerative land-practice plan. |
| Q6 | `image(20261225-020036).webp` | PASS | Useful bounded-evidence explanation, but did not fully state the specific failure modes to avoid. |
| Q7 | `image(20261225-020048).webp` | PASS | General decision-planning response; did not explain what governance principles transfer across scale and what mechanisms must change. |

The fixture's top-level `screenshot_integrity_verification` object records the exact digests and verification result for all seven records.

## Rebuild disposition

The fixture's `expected_response` values are rebuilt candidate answers, not transcriptions of the screenshot responses and not approved Gold Stars. They are retained as test baselines for the seven exact question families.

Q1 and Q5 receive additional source-grounding repairs. Q1 cites the canonical Constitutional Retrieval Protocol and Living Archive Constitutional Register, and the runtime evidence gate requires both exact canonical source bodies before it can label the answer Archive-supported. The answer does not pretend to adjudicate an unspecified Codex passage: a concrete discrepancy still requires the exact Codex and public explanation to be retrieved and compared. Q5 cites the Applied Stewardship Field Guides and Volume I — Regenerative Land & Food Systems; the runtime evidence gate requires both exact canonical source bodies before it can attribute the practice domains to the Archive. It still requires local ecological assessment rather than prescribing every listed practice to every site.

Q2 and Q6 remain method-only questions. They must not be forced into false Archive attribution. Q3, Q4, and Q7 may be general answers or Archive-supported answers, but any Archive attribution must carry verified evidence and may not claim automated semantic certification.

## Authority boundary

- Original screenshot outcomes remain immutable near-miss evidence.
- The rebuilt candidate answers remain candidates until Stage 1 is merged, deployed to Gerald's Workspace and USE2-Mirror, and verified through the live visitor path.
- Stage 2 Gold Star elevation requires the owner's retest of the exact deployed visitor-facing result and explicit elevation instruction bound to that commit and evidence.
- No canonical Gold Star registry entry, exact-answer authority, deterministic fallback authority, or semantic certification is created by this audit.
