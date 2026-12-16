#!/usr/bin/env python3
"""Provider- and Pinecone-independent API acceptance for the power/responsibility QA."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import urllib.error
import urllib.request

PORT = 10001
ENV = os.environ.copy()
ENV["PORT"] = str(PORT)
ENV["USE_REASONING_PROVIDER_MODE"] = "deterministic_only"
ENV["USE_PINECONE_RETRIEVAL_BYPASS"] = "true"

EXACT_QUESTION = "What is the relationship between power and responsibility?"
ALTERNATE_QUESTION = "How are power and responsibility connected?"
EXACT_PROCESSING = "final_visitor_boundary_exact_gold_standard"
SYNTHESIS_PROCESSING = "final_visitor_boundary_power_responsibility_synthesis"


def start_server():
    return subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", str(PORT)],
        env=ENV,
    )


def ask(question, server):
    body = json.dumps({"query": question, "history": []}).encode("utf-8")
    request = urllib.request.Request(
        f"http://127.0.0.1:{PORT}/api/query",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    last_error = None
    deadline = time.monotonic() + 180
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                payload = json.loads(response.read().decode("utf-8"))
                if response.status != 200:
                    raise AssertionError(f"HTTP {response.status}: {payload}")
                return payload
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise AssertionError(f"API returned HTTP {exc.code}: {detail[:1500]}") from exc
        except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
            last_error = exc
            if server.poll() is not None:
                raise RuntimeError(f"QA server exited before answering: {exc}") from exc
            time.sleep(1)
    raise TimeoutError(f"API did not become ready within 60 seconds: {last_error!r}")


def canonical_exact_answer():
    registry = json.loads(
        (Path(__file__).resolve().parents[2] / "docs" / "qa" / "gold_standard_registry.json")
        .read_text(encoding="utf-8")
    )
    records = [
        record for record in registry.get("records", [])
        if record.get("query") == EXACT_QUESTION
        and record.get("status") == "USER_APPROVED_GOLD_STANDARD"
        and (record.get("gold_star_capabilities") or {}).get("exact_answer_authority") is True
    ]
    if len(records) != 1:
        raise AssertionError(
            f"Expected exactly one exact-answer-authorized Gold Star record; found {len(records)}"
        )
    return records[0]


def main():
    exact_record = canonical_exact_answer()
    expected_exact_answer = str(exact_record.get("expected_response") or "").strip()
    if not expected_exact_answer:
        raise AssertionError("Canonical exact Gold Star answer is empty")

    server = start_server()
    try:
        print(f"Registry API acceptance server pid={server.pid}", flush=True)

        exact_result = ask(EXACT_QUESTION, server)
        exact_answer = str(exact_result.get("response") or "").strip()
        exact_processing = str(exact_result.get("processing") or "")
        if exact_processing != EXACT_PROCESSING:
            raise AssertionError(
                f"Exact approved question did not use its authorized final boundary: {exact_processing!r}"
            )
        if exact_answer != expected_exact_answer:
            raise AssertionError(
                "Exact approved answer differs from the canonical registry record"
            )
        print(
            f"STANDALONE_QA_PASS: exact approved question [{exact_processing}]",
            flush=True,
        )

        alternate_result = ask(ALTERNATE_QUESTION, server)
        alternate_answer = str(alternate_result.get("response") or "")
        alternate_processing = str(alternate_result.get("processing") or "")
        if "Power and responsibility are connected" not in alternate_answer:
            raise AssertionError(
                f"Answer-first synthesis missing for alternate wording: {alternate_answer[:500]!r}"
            )
        if alternate_processing != SYNTHESIS_PROCESSING:
            raise AssertionError(
                f"Alternate wording did not reach relational synthesis boundary: {alternate_processing!r}"
            )
        print(
            f"STANDALONE_QA_PASS: alternate relational wording [{alternate_processing}]",
            flush=True,
        )
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait(timeout=5)


if __name__ == "__main__":
    main()
