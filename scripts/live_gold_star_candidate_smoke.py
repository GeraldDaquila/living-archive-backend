#!/usr/bin/env python3
"""Candidate-scoped live acceptance for newly approved Gold Stars and Stage 1 retests.

Inventory-wide relevance and transfer regressions remain in their independent QA
workflow. This script verifies only the exact candidate whose registry transition
or explicit manual dispatch initiated the run.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

# Executed as `python scripts/...`, Python places this file's directory on
# sys.path. Add the repository root so backend modules resolve consistently
# both as a CLI script and when imported by pytest.
REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from guide_doorway_registry import QUERY_DOORWAYS

REGISTRY_PATH = "docs/qa/gold_standard_registry.json"
APPROVED = "USER_APPROVED_GOLD_STANDARD"
STAGE1 = "OWNER_AUTHORIZED_STAGE_1_RETEST"
PRIMARY_URL = os.environ.get("PRIMARY_URL", "https://living-archive-backend.onrender.com").rstrip("/")
MIRROR_URL = os.environ.get("MIRROR_URL", "https://living-archive-backend-mirror.onrender.com").rstrip("/")
EXPECTED_SHA = os.environ.get("EXPECTED_RUNTIME_SHA", "").strip()
DEPLOYMENT_WAIT_SECONDS = 180
DEPLOYMENT_POLL_SECONDS = 10
REQUEST_TIMEOUT_SECONDS = 240
MAX_QUERY_ATTEMPTS = 2


def records_by_id(registry: dict) -> dict[str, tuple[str, dict]]:
    found: dict[str, tuple[str, dict]] = {}
    for collection, kind in (("records", "gold_star"), ("exact_query_release_candidates", "stage1")):
        for record in registry.get(collection, []):
            benchmark_id = str(record.get("benchmark_id") or "").strip()
            if not benchmark_id:
                raise ValueError(f"{collection} contains a record without benchmark_id")
            if benchmark_id in found:
                raise ValueError(f"duplicate candidate benchmark_id across registry collections: {benchmark_id}")
            found[benchmark_id] = (kind, record)
    return found


def candidates_for_push(base: dict, current: dict) -> list[str]:
    old = records_by_id(base)
    new = records_by_id(current)
    selected = []
    for benchmark_id, (kind, record) in new.items():
        status = record.get("status")
        prior_status = old.get(benchmark_id, (None, {}))[1].get("status")
        eligible = status == APPROVED if kind == "gold_star" else status == STAGE1
        previously_eligible = prior_status == (APPROVED if kind == "gold_star" else STAGE1)
        # Gold Star inventory is tested only on a new approval transition.
        # A Stage 1 retest remains active until owner review, so every deployment
        # while that retest is pending must be checked against its exact response.
        if (kind == "gold_star" and eligible and not previously_eligible) or (kind == "stage1" and eligible):
            selected.append(benchmark_id)
    return sorted(selected)


def candidate_for(registry: dict, benchmark_id: str) -> tuple[str, dict]:
    candidate = records_by_id(registry).get(benchmark_id)
    if candidate is None:
        raise ValueError(f"candidate not found in canonical registry: {benchmark_id}")
    kind, record = candidate
    expected_status = APPROVED if kind == "gold_star" else STAGE1
    if record.get("status") != expected_status:
        raise ValueError(f"candidate {benchmark_id} status must be {expected_status}")
    return candidate


def _json_request(url: str, *, payload: dict | None = None, timeout: int = 15) -> tuple[int, dict]:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {"Accept": "application/json", "User-Agent": "Living-Archive-Candidate-Acceptance/1.0"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers, method="POST" if data is not None else "GET")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        status = exc.code
        exc.close()
        return status, {}


def wait_for_deployment(service: str, base_url: str, expected_sha: str) -> dict:
    deadline = time.monotonic() + DEPLOYMENT_WAIT_SECONDS
    last = None
    while time.monotonic() < deadline:
        try:
            status, audit = _json_request(base_url + "/api/integration-audit", timeout=15)
            last = {
                "http_status": status,
                "deployment_commit_sha": audit.get("deployment_commit_sha"),
                "fingerprint": audit.get("fingerprint"),
            }
            if (
                status == 200
                and audit.get("deployment_commit_sha") == expected_sha
                and str(audit.get("fingerprint") or "").startswith("USE-")
                and audit.get("source_sha256")
            ):
                print(f"{service} exact deployment PASS: {last}")
                return audit
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            last = type(exc).__name__
        print(f"{service} awaiting exact deployment {expected_sha}: {last}")
        time.sleep(DEPLOYMENT_POLL_SECONDS)
    raise RuntimeError(f"{service} did not expose expected deployment {expected_sha} within {DEPLOYMENT_WAIT_SECONDS}s; last={last}")


def post_exact_query(service: str, base_url: str, query: str, expected: str) -> dict:
    last_error = None
    for attempt in range(1, MAX_QUERY_ATTEMPTS + 1):
        try:
            status, payload = _json_request(
                base_url + "/api/query",
                payload={"query": query, "history": []},
                timeout=REQUEST_TIMEOUT_SECONDS,
            )
            if status in {429, 502, 503, 504} and attempt < MAX_QUERY_ATTEMPTS:
                print(f"{service} transient visitor-query HTTP {status}; one bounded retry")
                time.sleep(3)
                continue
            if status != 200:
                raise RuntimeError(f"{service} candidate visitor query returned HTTP {status}")
            answer = str(payload.get("response") or "").strip()
            if payload.get("ok") is not True or answer != expected:
                raise AssertionError(
                    f"{service} candidate answer mismatch: ok={payload.get('ok')}, "
                    f"actual_chars={len(answer)}, expected_chars={len(expected)}, "
                    f"processing={payload.get('processing')}, route_source={payload.get('route_source')}"
                )
            print(
                f"{service} candidate exact-answer PASS; chars={len(answer)}; "
                f"processing={payload.get('processing')}; route_source={payload.get('route_source')}"
            )
            return payload
        except (urllib.error.URLError, TimeoutError) as exc:
            last_error = exc
            if attempt == MAX_QUERY_ATTEMPTS:
                break
            print(f"{service} transient visitor-query transport failure; one bounded retry ({type(exc).__name__})")
            time.sleep(3)
    raise RuntimeError(f"{service} candidate visitor query failed after {MAX_QUERY_ATTEMPTS} bounded attempts: {type(last_error).__name__}")


def validate_stage1_doorway(
    service: str,
    payload: dict,
    doorway: dict,
    expected_route: str = "guide_final_visitor_boundary",
    expected_source: str = "canonical_query_doorway_registry",
) -> None:
    expected_title = str(doorway.get("title") or "").strip()
    expected_url = str(doorway.get("url") or "").strip()
    expected_rationale = str(doorway.get("rationale") or "").strip()
    recommendation = payload.get("recommendation")
    canonical_aliases = [
        "recommendation", "canonical_doorway", "authoritative_doorway",
        "continue_exploring", "continuation_resource", "follow_up_resource", "doorway",
    ]
    optional_aliases = (
        "recommendations", "canonical_recommendation", "archive_doorway",
        "continue_exploring", "continuation_resource", "follow_up_resource", "doorway",
        "recommendation_canonical_primary", "recommendation_canonical_secondary",
        "recommendation_canonical", "recommended_resource", "recommended_resources",
        "related_resource",
    )
    exposed = {key: payload.get(key) for key in optional_aliases if key not in canonical_aliases and payload.get(key)}
    alias_mismatches = [
        key for key in canonical_aliases
        if payload.get(key) != recommendation
    ]
    if (
        not expected_title
        or not expected_url
        or not isinstance(recommendation, dict)
        or recommendation.get("title") != expected_title
        or recommendation.get("url") != expected_url
        or (expected_rationale and recommendation.get("rationale") != expected_rationale)
        or str(payload.get("doorway_title") or "").strip() != expected_title
        or str(payload.get("doorway_url") or "").strip() != expected_url
        or payload.get("doorway_decision") != "selected"
        or payload.get("doorway_selection_source") != expected_source
        or alias_mismatches
        or exposed
        or payload.get("route_source") != expected_route
    ):
        raise AssertionError(
            f"{service} candidate doorway/final-boundary mismatch: "
            f"title={payload.get('doorway_title')!r}; url={payload.get('doorway_url')!r}; "
            f"alias_mismatches={alias_mismatches}; unexpected_aliases={list(exposed)}; "
            f"route_source={payload.get('route_source')!r}; source={payload.get('doorway_selection_source')!r}"
        )


def validate_no_doorway(service: str, payload: dict, benchmark_id: str) -> None:
    doorway_fields = (
        "recommendation", "recommendations", "canonical_doorway", "authoritative_doorway",
        "canonical_recommendation", "archive_doorway", "recommendation_canonical_primary",
        "recommendation_canonical_secondary", "recommendation_canonical",
        "recommended_resource", "recommended_resources", "continue_exploring",
        "continuation_resource", "follow_up_resource", "doorway", "related_resource",
        "doorway_title", "doorway_url",
    )
    exposed = {key: payload.get(key) for key in doorway_fields if payload.get(key)}
    if exposed:
        raise AssertionError(
            f"{service} candidate {benchmark_id} exposed an unapproved doorway: {sorted(exposed)}"
        )


def validate_candidate(benchmark_id: str, registry: dict, expected_sha: str) -> str:
    kind, record = candidate_for(registry, benchmark_id)
    capabilities = record.get("gold_star_capabilities") or {}
    if kind == "stage1":
        required_false = ("active_quality_contributor", "deterministic_fallback_eligible", "doorway_authority")
        if capabilities.get("exact_answer_authority") is not True or capabilities.get("exact_question_only_serving") is not True:
            raise ValueError(f"Stage 1 candidate {benchmark_id} must retain exact-question-only answer authority")
        if any(capabilities.get(field) is not False for field in required_false):
            raise ValueError(f"Stage 1 candidate {benchmark_id} exceeds its approved authority boundary")
    if kind == "gold_star" and capabilities.get("exact_answer_authority") is not True:
        print(
            f"{benchmark_id}: live exact-query acceptance NOT APPLICABLE; "
            "approved record grants no exact-answer runtime authority. "
            "Registry, owner-approval, and runtime-boundary checks remain authoritative."
        )
        return "not_applicable_no_exact_answer_authority"

    query = str(record.get("query") or "").strip()
    expected = str(record.get("expected_response") or "").strip()
    if not query or not expected:
        raise ValueError(f"candidate {benchmark_id} is missing query or expected_response")
    if not expected_sha:
        raise ValueError("EXPECTED_RUNTIME_SHA is required for candidate live acceptance")

    services = {"primary": PRIMARY_URL, "mirror": MIRROR_URL}
    for service, base_url in services.items():
        wait_for_deployment(service, base_url, expected_sha)
    answers = {
        service: post_exact_query(service, base_url, query, expected)
        for service, base_url in services.items()
    }
    if answers["primary"]["response"] != answers["mirror"]["response"]:
        raise AssertionError(f"{benchmark_id}: primary/mirror candidate response parity failed")

    # Exact Gold Star answers are serialized by the Guide's outer visitor
    # boundary too; processing identifies exact-standard delivery separately.
    expected_route = "guide_final_visitor_boundary"
    for service, payload in answers.items():
        if payload.get("route_source") != expected_route:
            raise AssertionError(
                f"{service} candidate {benchmark_id} used route_source={payload.get('route_source')!r}; "
                f"expected {expected_route!r}"
            )

    doorway = record.get("expected_doorway")
    if kind == "stage1" and isinstance(doorway, dict):
        for service, payload in answers.items():
            validate_stage1_doorway(service, payload, doorway)
    elif kind == "gold_star":
        if capabilities.get("doorway_authority") is True and isinstance(doorway, dict):
            approved_doorway = doorway
            doorway_source = "canonical_gold_star_registry"
        else:
            # A Gold Star answer's doorway_authority is deliberately independent
            # of the exact-query doorway registry. A separately reviewed exact
            # question/destination pair may still receive its own card without
            # widening the answer record's authority.
            approved_doorway = QUERY_DOORWAYS.get(query.strip().casefold())
            doorway_source = "canonical_query_doorway_registry"
        for service, payload in answers.items():
            if isinstance(approved_doorway, dict):
                validate_stage1_doorway(
                    service, payload, approved_doorway, expected_route,
                    expected_source=doorway_source,
                )
            else:
                validate_no_doorway(service, payload, benchmark_id)
    print(f"{benchmark_id}: candidate-scoped primary/mirror acceptance PASS")
    return "pass"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate-id", action="append", default=[], help="Explicit benchmark ID; repeatable")
    parser.add_argument("--base-sha", help="Compare canonical registry against this commit and select only newly eligible candidates")
    args = parser.parse_args()

    registry = json.loads(Path(REGISTRY_PATH).read_text(encoding="utf-8"))
    candidate_ids = list(args.candidate_id)
    if args.base_sha:
        base_text = subprocess.check_output(
            ["git", "show", f"{args.base_sha}:{REGISTRY_PATH}"], text=True
        )
        candidate_ids.extend(candidates_for_push(json.loads(base_text), registry))
    candidate_ids = sorted(set(candidate_ids))
    if not candidate_ids:
        print("No newly eligible Gold Star or Stage 1 candidate in this push; candidate live acceptance skipped.")
        return 0

    outcomes = []
    for benchmark_id in candidate_ids:
        outcomes.append((benchmark_id, validate_candidate(benchmark_id, registry, EXPECTED_SHA)))
    print("Candidate acceptance summary: " + "; ".join(f"{key}={value}" for key, value in outcomes))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
