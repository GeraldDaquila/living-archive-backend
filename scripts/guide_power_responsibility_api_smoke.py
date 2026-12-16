"""Local deterministic API acceptance for the power/responsibility synthesis boundary."""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request


def main() -> int:
    port = 10001
    env = os.environ.copy()
    env["PORT"] = str(port)
    env["USE_REASONING_PROVIDER_MODE"] = "deterministic_only"
    env["USE_PINECONE_RETRIEVAL_BYPASS"] = "true"
    server = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", str(port)],
        env=env,
    )

    readiness_deadline = time.monotonic() + 180
    last_readiness_error = None
    while time.monotonic() < readiness_deadline:
        if server.poll() is not None:
            raise RuntimeError("QA server exited before becoming ready")
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=2):
                break
        except OSError as exc:
            last_readiness_error = exc
            time.sleep(1)
    else:
        raise RuntimeError(
            f"QA server did not become ready within 180 seconds: {last_readiness_error}"
        )

    def ask(question: str) -> dict:
        body = json.dumps({"query": question, "history": []}).encode("utf-8")
        request = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/query",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=120) as response:
            data = json.loads(response.read().decode("utf-8"))
            if response.status != 200:
                raise RuntimeError(f"HTTP {response.status}: {data}")
            return data

    try:
        cases = (
            (
                "What is the relationship between power and responsibility?",
                "final_visitor_boundary_exact_gold_standard",
            ),
            (
                "How are power and responsibility connected?",
                "final_visitor_boundary_power_responsibility_synthesis",
            ),
        )
        for question, expected_processing in cases:
            result = ask(question)
            answer = str(result.get("response") or "")
            processing = str(result.get("processing") or "")
            if "Power and responsibility are connected" not in answer:
                raise AssertionError(
                    f"Answer-first synthesis missing for {question!r}: {answer[:500]}"
                )
            if processing != expected_processing:
                raise AssertionError(f"Final visitor boundary not reached: {processing!r}")
            print(f"POWER_RESPONSIBILITY_API_ACCEPTANCE_PASS: {question} [{processing}]")
        return 0
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait(timeout=5)


if __name__ == "__main__":
    raise SystemExit(main())
