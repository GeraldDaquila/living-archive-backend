# Exact-byte output evidence utility

Added `transport_output_bytes_evidence.py` as a candidate-only primitive to compute SHA-256 and byte length from an explicit `bytes` object, bind it to invocation/provider/model, and recompute it at an acceptance boundary. It rejects text and mutable-buffer coercion to force the adapter to make byte encoding explicit.

Added six tests for computed digest, exact-byte recomputation, byte mutation, identity cross-binding, type rejection, and immutable evidence shape.

## What this proves—and does not

It proves the digest equals the bytes supplied to this helper and, on validation, the bytes supplied again at acceptance. It does not prove those bytes came from the physical provider response, were the adapter's exact extraction payload, or were the bytes actually accepted by Provider Bank. The future integration must call this at the real adapter boundary and at the actual acceptance consumer, with invocation context carried by trusted code.

GitHub-only source/test/doc edits. No local test execution; no exact-head Actions run observed yet. No provider wiring, live traffic, credentials, production branch, Render, registry, or runtime policies changed.
