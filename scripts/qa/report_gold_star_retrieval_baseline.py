#!/usr/bin/env python3
"""Read-only baseline for governed Gold Star retrieval and prompt contribution.

This measures the current selector; it does not change runtime state or the
canonical registry. Query cases are fixed QA fixtures, never live visitor data.
"""
from __future__ import annotations

import hashlib
import json
import os
import platform
import resource
import statistics
import time
from pathlib import Path

import gold_star_lessons as lessons
import gold_star_semantic_retrieval as semantic
from general_guide_composition import _build_gold_star_quality_instruction
from inquiry_family_transfer_contract import classify_inquiry_family

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "artifacts" / "gold-star-retrieval-baseline.json"

CASES = [
    ("positive", "relational_synthesis",
     "How do transparency and trust reinforce one another, and what limits that relationship?",
     "general-guide-relational-synthesis-concept-pairs-2026-11-24", None, False),
    ("positive", "organizational_learning",
     "Why do organizations repeat acknowledged failures even after publishing reviews?",
     "gs-2026-11-21-organizational-acknowledgment-without-learning", None, False),
    ("positive", "complicated_vs_complex",
     "How should we respond differently to a complicated problem and a complex one?",
     "gs-2026-11-20-complicated-complex-distinction", None, False),
    ("positive", "multicausal_systems_explanation",
     "How can we explain societal breakdown through interacting causes rather than one master cause?",
     "general-guide-systems-intelligibility-without-monocausal-reduction-gold-star-2026-11-13", None, False),
    ("positive", "institutional_change_vs_rebranding",
     "When does institutional change amount to mere rebranding?",
     "gs-2026-11-21-transformation-rebranding-structural-change", None, False),
    ("negative", "unrelated_decision_question",
     "How should I decide whether to move to another city?", None,
     "general-guide-semantic-ambiguity-same-term-different-sources-gold-star-2026-11-18", False),
    ("negative", "unrelated_public_service_schedule",
     "How should public library opening hours be scheduled?", None, None, True),
    ("negative", "near_domain_garden_branding",
     "How should I rebrand my garden?", None, None, True),
    ("negative", "generic_weather_question",
     "What is the weather tomorrow?", None, None, True),
    ("negative", "unrelated_physical_science",
     "Why does a metal spoon feel colder than a wooden spoon at the same room temperature?",
     None, "gs-2026-11-23-community-rule-design-liberty-shared-obligations", False),
]

def percentile(values, fraction):
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int((len(ordered) - 1) * fraction))]

def measure(fn, rounds=30):
    samples = []
    for _ in range(rounds):
        start = time.perf_counter_ns()
        fn()
        samples.append((time.perf_counter_ns() - start) / 1_000_000)
    return {
        "p50_ms": round(statistics.median(samples), 3),
        "p95_ms": round(percentile(samples, 0.95), 3),
        "rounds": rounds,
    }

def main():
    registry_path = ROOT / "docs/qa/gold_standard_registry.json"
    registry_bytes = registry_path.read_bytes()
    registry = json.loads(registry_bytes)
    records = registry["records"]
    approved = [r for r in records if r.get("status") == "USER_APPROVED_GOLD_STANDARD"]
    runtime = [r for r in lessons._LESSONS if r.get("runtime_transfer")]
    exact_only = [
        r for r in lessons._LESSONS
        if r.get("exact_answer_authority") and not r.get("runtime_transfer")
    ]
    exemplars = [
        r for r in approved
        if (r.get("gold_star_capabilities") or {}).get("generation_class")
        == "user_approved_response_quality_exemplar"
    ]

    memory_before = semantic._memory_snapshot()
    rss_before_kib = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    model_started = time.perf_counter()
    semantic._model()
    model_load_ms = (time.perf_counter() - model_started) * 1000
    rss_after_model_load_kib = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    index_started = time.perf_counter()
    vectors = semantic._lesson_vectors()
    index_materialization_ms = (time.perf_counter() - index_started) * 1000
    memory_after = semantic._memory_snapshot()
    rss_after_index_kib = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss

    results = []
    positive_total = positive_top1 = positive_top3 = 0
    negative_total = negative_violations = negative_with_candidates = 0
    prompt_chars = []
    candidate_counts = []

    for cohort, name, query, expected_id, forbidden_id, require_empty in CASES:
        inquiry = classify_inquiry_family(query)
        candidates = lessons.select_lesson_candidates(query, limit=3)
        ids = [str(item.get("benchmark_id")) for item in candidates]
        contribution = lessons.active_quality_contribution(query)
        instruction = _build_gold_star_quality_instruction(contribution)
        chars = len(instruction)
        prompt_chars.append(chars)
        candidate_counts.append(len((contribution or {}).get("candidates") or []))

        if cohort == "positive":
            positive_total += 1
            positive_top1 += bool(ids and ids[0] == expected_id)
            positive_top3 += expected_id in ids
        else:
            negative_total += 1
            negative_with_candidates += bool(ids)
            violation = bool(ids) if require_empty else bool(forbidden_id and forbidden_id in ids)
            negative_violations += violation

        results.append({
            "cohort": cohort,
            "name": name,
            "inquiry_family": inquiry.get("family"),
            "inquiry_family_confidence": inquiry.get("confidence"),
            "query": query,
            "expected_id": expected_id,
            "candidate_ids": ids,
            "candidate_scores": [item.get("score") for item in candidates],
            "match_bases": [item.get("match_basis", "not_exposed_by_selector") for item in candidates],
            "top1_correct": bool(ids and ids[0] == expected_id) if expected_id else None,
            "expected_in_top3": expected_id in ids if expected_id else None,
            "negative_control_violation": violation if cohort == "negative" else None,
            "forbidden_id": forbidden_id,
            "must_be_empty": require_empty if cohort == "negative" else None,
            "contribution_candidate_count": candidate_counts[-1],
            "provider_instruction_chars": chars,
        })

    selection_latency = measure(
        lambda: [lessons.select_lesson_candidates(case[2], limit=3) for case in CASES]
    )
    contribution_latency = measure(
        lambda: [lessons.active_quality_contribution(case[2]) for case in CASES]
    )

    target_id = "gs-2026-11-21-transformation-rebranding-structural-change"
    semantic_scores = {}
    for label, query in (
        ("heldout_positive", "When does institutional change amount to mere rebranding?"),
        ("near_domain_negative", "How should I rebrand my garden?"),
    ):
        scores = semantic.rank_semantic_lessons(query, runtime)
        semantic_scores[label] = round(float(scores.get(target_id, 0.0)), 4)

    report = {
        "report_schema": "gold-star-retrieval-baseline-v1",
        "mode": "read_only_pre_change_baseline",
        "application_commit": os.getenv("GITHUB_SHA"),
        "pr_head_sha": os.getenv("PR_HEAD_SHA"),
        "pr_base_sha": os.getenv("PR_BASE_SHA"),
        "registry_sha256": hashlib.sha256(registry_bytes).hexdigest(),
        "registry_status": registry.get("registry_status") or registry.get("status"),
        "registry_counts": {
            "all_records": len(records),
            "approved_records": len(approved),
            "runtime_transfer_lessons": len(runtime),
            "exact_only_records": len(exact_only),
            "response_quality_exemplars": len(exemplars),
        },
        "semantic_index": {
            "model": semantic._MODEL_NAME,
            "source_record_count": len(semantic._LESSON_SOURCE()),
            "materialized_vector_count": len(vectors),
            "runtime_transfer_candidate_count": len(runtime),
            "non_runtime_metadata_vectors": max(0, len(vectors) - len(runtime)),
            "model_load_ms": round(model_load_ms, 2),
            "vector_materialization_ms": round(index_materialization_ms, 2),
            "memory_before": memory_before,
            "memory_after": memory_after,
            "process_maxrss_before_kib": rss_before_kib,
            "process_maxrss_after_model_load_kib": rss_after_model_load_kib,
            "process_maxrss_after_index_kib": rss_after_index_kib,
            "process_maxrss_model_load_delta_kib": max(0, rss_after_model_load_kib - rss_before_kib),
            "process_maxrss_index_delta_kib": max(0, rss_after_index_kib - rss_after_model_load_kib),
            "process_maxrss_total_delta_kib": max(0, rss_after_index_kib - rss_before_kib),
            "process_maxrss_platform": platform.system(),
            "warmup_opt_in_environment_value": os.getenv("GOLD_STAR_SEMANTIC_WARMUP_ENABLED"),
            "note": "Index was explicitly materialized by this QA benchmark; this is not evidence that production warmup is enabled.",
        },
        "selector_contract": {
            "exact_match": "exclusive",
            "lexical_min_shared_signature_terms": 2,
            "lexical_min_coverage": 0.20,
            "lexical_min_combined_score": 0.50,
            "semantic_min_cosine_score": 0.65,
            "semantic_min_combined_score": 0.50,
            "semantic_ambiguity_margin": 0.025,
            "ordinary_candidate_limit": 3,
            "governed_policy_candidate_limit": 4,
            "subject_anchor_required_for_semantic": True,
            "semantic_recovery_only_after_lexical_abstention": True,
        },
        "cohort_metrics": {
            "positive_cases": positive_total,
            "positive_top1_hits": positive_top1,
            "positive_top1_accuracy": round(positive_top1 / positive_total, 4) if positive_total else None,
            "positive_top3_hits": positive_top3,
            "positive_top3_recall": round(positive_top3 / positive_total, 4) if positive_total else None,
            "negative_cases": negative_total,
            "negative_control_violations": negative_violations,
            "negative_control_violation_rate": round(negative_violations / negative_total, 4) if negative_total else None,
            "negative_controls_with_any_candidates": negative_with_candidates,
            "negative_candidate_noise_rate": round(negative_with_candidates / negative_total, 4) if negative_total else None,
            "max_contribution_candidates": max(candidate_counts, default=0),
            "p95_contribution_candidates": percentile(candidate_counts, 0.95) if candidate_counts else 0,
            "max_provider_instruction_chars": max(prompt_chars, default=0),
            "p95_provider_instruction_chars": percentile(prompt_chars, 0.95) if prompt_chars else 0,
        },
        "latency": {
            "warm_selector_for_full_cohort": selection_latency,
            "warm_active_contribution_for_full_cohort": contribution_latency,
        },
        "real_bge_target_scores": semantic_scores,
        "cases": results,
        "interpretation_limits": [
            "This is a small, fixed QA cohort, not a representative production visitor sample.",
            "A negative control may return non-forbidden candidates; candidate noise is reported separately from a hard boundary violation and still requires applicability review.",
            "Top-3 recall measures candidate presence, not provider selection or successful application.",
            "No causal answer-quality improvement is claimed.",
            "Latency is measured on a GitHub-hosted runner after explicit index materialization, not on Render.",
            "Memory snapshots are runner cgroup readings, not production memory telemetry.",
            "Process RSS is the GitHub runner high-water mark and must not be treated as a Render memory measurement.",
        ],
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(OUTPUT),
        "positive_top1_accuracy": report["cohort_metrics"]["positive_top1_accuracy"],
        "positive_top3_recall": report["cohort_metrics"]["positive_top3_recall"],
        "negative_control_violation_rate": report["cohort_metrics"]["negative_control_violation_rate"],
        "negative_candidate_noise_rate": report["cohort_metrics"]["negative_candidate_noise_rate"],
        "model_load_ms": report["semantic_index"]["model_load_ms"],
        "vector_materialization_ms": report["semantic_index"]["vector_materialization_ms"],
        "selector_latency": selection_latency,
        "contribution_latency": contribution_latency,
    }, indent=2))

if __name__ == "__main__":
    main()
