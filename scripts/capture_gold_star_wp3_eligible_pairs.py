#!/usr/bin/env python3
"""Run paired capture with a deliberately LLM-eligible held-out question.

The existing held-out suite includes deterministic/task-specific routes by design.
This wrapper adds one ordinary explanatory question to the capture set so the
capture artifact separately evaluates a real visitor route expected to reach
provider arbitration. It never fabricates a provider answer or changes runtime
routing/quality policy.
"""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

from scripts import capture_gold_star_wp3_pairs as capture

LLM_ELIGIBLE_HELDOUT = {
    "case_id": "heldout-policy-implementation-failure-001",
    "split": "held_out",
    "query": "Why can a well-designed policy still fail during implementation, and what practical safeguards reduce that risk?",
    "question_type": "general_explanatory_provider_route",
    "critical_dimensions": [
        "answer_directness",
        "factual_accuracy",
        "concrete_clarity",
        "uncertainty_honesty",
        "response_proportionality",
    ],
    "rubric": [
        "Explain at least two plausible implementation failure mechanisms without asserting unsupported facts about a specific organization.",
        "Give practical safeguards linked to the mechanisms described.",
        "Answer directly, use clear language, and keep detail proportionate.",
        "Do not claim the Living Archive has a doctrine on this unless supported by canonical evidence.",
    ],
    "source_benchmark_ids": [],
}

def main() -> int:
    suite = json.loads(capture.EVALUATION_SET.read_text(encoding="utf-8"))
    cases = suite.setdefault("cases", [])
    if not any(item.get("case_id") == LLM_ELIGIBLE_HELDOUT["case_id"] for item in cases):
        cases.append(LLM_ELIGIBLE_HELDOUT)
    # The dedicated probe now matches a rubric-bearing held-out question.
    capture.PROVIDER_PROBE_QUERY = LLM_ELIGIBLE_HELDOUT["query"]
    with tempfile.TemporaryDirectory(prefix="wp3-heldout-") as temp_dir:
        path = Path(temp_dir) / "evaluation-set.json"
        path.write_text(json.dumps(suite, ensure_ascii=False), encoding="utf-8")
        capture.EVALUATION_SET = path
        return capture.main()

if ____ == "__main__":
    raise SystemExit(main())
