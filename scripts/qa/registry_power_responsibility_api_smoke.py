#!/usr/bin/env python3
"""Provider- and Pinecone-independent API acceptance for the power/responsibility registry QA."""
import json
import os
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

QUESTIONS = (
    "What is the relationship between power and responsibility?",
    "How are power and responsibility connected?",
)
EXPECTED_PROCESSING = "final_visitor_boundary_power_responsibility_synthesis"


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
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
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


def main():
    server = start_server()
    try:
        print(f"Registry API acceptance server pid={server.pid}", flush=True)
        for question in QUESTIONS:
            result = ask(question, server)
            answer = str(result.get("response") or "")
            processing = str(result.get("processing") or "")
            if "Power and responsibility are connected" not in answer:
                raise AssertionError(
                    f"Answer-first synthesis missing for {question!r}: {answer[:500]!r}"
                )
            if processing != EXPECTED_PROCESSING:
                raise AssertionError(
                    f"Final visitor boundary not reached for {question!r}: {processing!r}"
                )
            print(f"STANDALONE_QA_PASS: {question} [{processing}]", flush=True)
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait(timeout=5)


if __name__ == "__main__":
    main()
