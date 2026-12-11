import unittest
import threading
import time
from unittest.mock import patch

import provider_health_store
from provider_health_store import (
    TIMEOUT_SECONDS,
    BACKGROUND_TIMEOUT_SECONDS,
    export_health_states,
    load_remote_states_nonblocking,
    merge_health_state,
    save_remote_states,
    save_remote_states_async,
)
import provider_bank
import provider_gateway_service



def _synthetic_transport_evidence(parsed, raw, attempt_id):
    """Construct internally consistent transport provenance for gateway unit fixtures."""
    import hashlib
    import json

    digest = lambda value: hashlib.sha256(value).hexdigest()
    canonical_payload = json.dumps(
        parsed, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    raw_output = str(raw).encode("utf-8")
    body = json.dumps(
        {"provider_response": str(raw)}, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    candidate_digest = digest(raw_output)
    return {
        "evidence_version": "provider-attempt-transport-v1",
        "selected_attempt_id": attempt_id,
        "provider": "synthetic",
        "model": "offline-fake",
        "candidate_output_sha256": candidate_digest,
        "accepted_payload_sha256": digest(canonical_payload),
        "selection_stage": "provider_bank_parse_normalize_validate",
        "evidence_complete": True,
        "evidence_records": [{
            "evidence_class": "raw_http_response_body",
            "provider": "synthetic",
            "model": "offline-fake",
            "http_status": 200,
            "body_bytes": len(body),
            "body_sha256": digest(body),
            "body_complete": True,
            "response_received": True,
            "logical_attempt_id": attempt_id,
            "physical_response_id": "physical-" + attempt_id,
            "candidate_output_sha256": candidate_digest,
        }],
    }


class ProviderHealthStoreTests(unittest.TestCase):
    def test_hrn_voice_repair_gateway_explicitly_uses_text_mode(self):
        response = {
            "ok": True,
            "parsed": {"text": "bridge-ok"},
            "provider": "groq",
            "model": "openai/gpt-oss-20b",
            "preference_order": ["groq:openai/gpt-oss-20b"],
            "_provider_invocation_id": "health-text-attempt",
            "provider_transport_evidence": _synthetic_transport_evidence(
                {"text": "bridge-ok"}, "bridge-ok", "health-text-attempt"
            ),
        }
        with patch.object(provider_gateway_service, "provider_bank_route", return_value=response) as route:
            result = provider_gateway_service.execute(
                operation="hrn_voice_repair",
                messages=[{"role": "user", "content": "Reply with exactly: bridge-ok"}],
                max_tokens=128,
                use_core=object(),
                schema=None,
            )
        self.assertEqual(route.call_args.kwargs["schema"], {"mode": "text"})
        self.assertEqual(result["result"], {"text": "bridge-ok"})

    def test_json_gateway_operations_keep_their_existing_schema_mode(self):
        response = {
            "ok": True,
            "parsed": {"response": "structured"},
            "provider": "groq",
            "model": "openai/gpt-oss-20b",
            "preference_order": ["groq:openai/gpt-oss-20b"],
        }
        with patch.object(provider_gateway_service, "provider_bank_route", return_value=response) as route:
            provider_gateway_service.execute(
                operation="mini_use",
                messages=[{"role": "user", "content": "Return a JSON object."}],
                max_tokens=128,
                use_core=object(),
                schema=None,
            )
        self.assertIsNone(route.call_args.kwargs["schema"])

    def test_text_mode_does_not_inject_json_object_instruction(self):
        messages = [{"role": "user", "content": "Reply with exactly: bridge-ok"}]
        result = provider_bank._ensure_json_object_instruction(messages, {"mode": "text"})
        self.assertEqual(result, messages)

    def test_shared_health_identity_is_scoped_to_exact_provider_credential(self):
        with patch.dict("os.environ", {"GROQ_API_KEY": "primary-secret"}):
            primary = provider_bank._credential_fingerprint("groq")
            primary_key = provider_bank._model_state_key("groq", "model-a", primary)
        with patch.dict("os.environ", {"GROQ_API_KEY": "secondary-secret"}):
            secondary = provider_bank._credential_fingerprint("groq")
            secondary_key = provider_bank._model_state_key("groq", "model-a", secondary)
        with patch.dict("os.environ", {"GROQ_API_KEY": "primary-secret"}):
            same = provider_bank._credential_fingerprint("groq")
        self.assertNotEqual(primary, secondary)
        self.assertEqual(primary, same)
        self.assertNotEqual(primary_key, secondary_key)
        self.assertNotIn("primary-secret", primary_key)
        self.assertEqual(len(primary), 20)

    def test_shared_sync_ignores_legacy_and_other_credential_health(self):
        provider = "groq"
        model = "model-isolation-test"
        with patch.dict("os.environ", {"GROQ_API_KEY": "secondary-secret"}):
            local_fp = provider_bank._credential_fingerprint(provider)
            state = {"models": {}, "quality": {}, "provider_cursor": 0, "model_cursors": {}}
            remote = {
                "legacy:groq:model-isolation-test": {
                    "provider": provider, "model": model, "state": "open",
                    "credential_fingerprint": local_fp, "last_failure": 100,
                },
                "v2:other-credential": {
                    "provider": provider, "model": model, "state": "open",
                    "credential_fingerprint": "0" * 20, "last_failure": 200,
                },
                "v2:matching-credential": {
                    "provider": provider, "model": model, "state": "open",
                    "credential_fingerprint": local_fp, "last_failure": 300,
                    "cooldown_until": time.time() + 500, "quarantine_until": 0,
                    "failures": 1, "consecutive_failures": 1, "category": "rate_limited",
                },
            }
            with patch.object(provider_bank, "_STATE", state), \
                 patch.object(provider_bank, "load_remote_states_nonblocking", return_value=remote):
                provider_bank._sync_shared_state()
            self.assertEqual(len(state["models"]), 1)
            merged = next(iter(state["models"].values()))
            self.assertEqual(merged["credential_fingerprint"], local_fp)
            self.assertEqual(merged["last_failure"], 300)
            self.assertEqual(merged["state"], "open")

    def test_quality_state_key_is_credential_scoped(self):
        with patch.dict("os.environ", {"GROQ_API_KEY": "primary-secret"}):
            primary = provider_bank._quality_key("generic", "groq", "model-a")
        with patch.dict("os.environ", {"GROQ_API_KEY": "secondary-secret"}):
            secondary = provider_bank._quality_key("generic", "groq", "model-a")
        self.assertNotEqual(primary, secondary)
        self.assertTrue(primary.startswith("quality:v2:"))

    def test_shared_health_bridge_timeout_cannot_consume_inference_budget(self):
        self.assertLessEqual(TIMEOUT_SECONDS, 0.3)

    def test_guide_allows_time_budgeted_fallback_candidates(self):
        self.assertEqual(provider_bank.GENERAL_GUIDE_FAST_FALLBACK_MAX_CANDIDATES, 6)
        self.assertEqual(provider_bank.GENERAL_GUIDE_FAST_FAILURE_WINDOW_SECONDS, 18.0)

    def test_newer_remote_failure_opens_local_state(self):
        local = {"provider": "groq", "model": "model-a", "state": "healthy", "last_failure": 0, "last_success": 10, "failures": 0, "consecutive_failures": 0, "cooldown_until": 0, "quarantine_until": 0}
        remote = {"provider": "groq", "model": "model-a", "state": "open", "last_failure": 20, "last_success": 10, "failures": 1, "consecutive_failures": 1, "cooldown_until": 100, "quarantine_until": 0, "last_error": "429", "category": "rate_limited"}
        merge_health_state(local, remote, now=30)
        self.assertEqual(local["state"], "open")
        self.assertEqual(local["last_failure"], 20)
        self.assertEqual(local["category"], "rate_limited")

    def test_newer_success_clears_stale_quarantine(self):
        local = {"provider": "gemini", "model": "model-b", "state": "open", "last_failure": 20, "last_success": 10, "failures": 1, "consecutive_failures": 1, "cooldown_until": 100, "quarantine_until": 0, "last_error": "429", "category": "rate_limited"}
        remote = {"provider": "gemini", "model": "model-b", "state": "healthy", "last_failure": 20, "last_success": 30, "failures": 1, "consecutive_failures": 0, "cooldown_until": 0, "quarantine_until": 0, "last_error": "", "category": ""}
        merge_health_state(local, remote, now=31)
        self.assertEqual(local["state"], "healthy")
        self.assertEqual(local["consecutive_failures"], 0)
        self.assertEqual(local["cooldown_until"], 0)

    def test_export_never_persists_probe_ownership(self):
        states = {"groq:model-a": {"provider": "groq", "model": "model-a", "state": "half_open", "probe_in_flight": True, "last_failure": 10}}
        exported = export_health_states(states)
        self.assertFalse(exported["groq:model-a"]["probe_in_flight"])

    def test_quality_cooldown_clears_only_after_newer_valid_success(self):
        local = {
            "provider": "groq", "model": "model-c",
            "state": "healthy", "last_failure": 0, "last_success": 20,
            "last_quality_failure": 30, "last_quality_success": 10,
            "quality_failures": 2, "quality_cooldown_until": 330,
            "quality_error": "prescriptive-language",
        }
        remote = {
            "provider": "groq", "model": "model-c",
            "state": "healthy", "last_failure": 0, "last_success": 20,
            "last_quality_failure": 30, "last_quality_success": 40,
            "quality_failures": 0, "quality_cooldown_until": 0,
            "quality_error": "",
        }
        merge_health_state(local, remote, now=41)
        self.assertEqual(local["quality_failures"], 0)
        self.assertEqual(local["quality_cooldown_until"], 0)
        self.assertEqual(local["quality_error"], "")

    def test_repeated_contract_rejections_trigger_quality_cooldown(self):
        state = {"models": {}, "quality": {}, "provider_cursor": 0, "model_cursors": {}}
        with patch.object(provider_bank, "_STATE", state), patch.object(provider_bank, "_persist_shared_state"), patch("provider_bank.time.time", side_effect=[100.0, 101.0]):
            provider_bank._record_quality_rejection("test", "model", "hrn_relational", "prescriptive-language")
            provider_bank._record_quality_rejection("test", "model", "hrn_relational", "prescriptive-language")
        model_state = state["quality"][provider_bank._quality_key("hrn_relational", "test", "model")]
        self.assertEqual(model_state["quality_failures"], 2)
        self.assertEqual(model_state["quality_cooldown_until"], 401.0)

    def test_quality_cooldown_excludes_candidate(self):
        state = {"models": {}, "quality": {}, "provider_cursor": 0, "model_cursors": {}}
        blocked_model = provider_bank.new_state("groq", "model-a")
        blocked_model["quality_failures"] = 2
        blocked_model["quality_cooldown_until"] = provider_bank.time.time() + 300
        blocked_model["credential_fingerprint"] = provider_bank._credential_fingerprint("groq")
        state["models"][provider_bank._model_state_key("groq", "model-a", blocked_model["credential_fingerprint"])] = blocked_model
        state["quality"][provider_bank._quality_key("generic", "groq", "model-a")] = {"provider": "groq", "model": "model-a", "operation": "generic", "credential_fingerprint": provider_bank._credential_fingerprint("groq"), "quality_failures": 2, "last_quality_failure": 1, "last_quality_success": 0, "quality_cooldown_until": blocked_model["quality_cooldown_until"], "quality_error": "prescriptive-language"}
        with patch.object(provider_bank, "_STATE", state), \
             patch.object(provider_bank, "_configured", return_value={"groq": ["model-a", "model-b"]}), \
             patch.object(provider_bank, "_eligible", return_value=(True, [])), \
             patch.object(provider_bank, "_capabilities", return_value=frozenset({"json_object"})):
            candidates = provider_bank.candidates(None, operation="generic")
        self.assertEqual([item["model"] for item in candidates], ["model-b"])

    def test_groq_model_daily_token_limit_uses_provider_retry_window(self):
        state = {
            "models": {
                provider_bank._model_state_key("groq", "openai/gpt-oss-20b", provider_bank._credential_fingerprint("groq") or "unconfigured"): dict(provider_bank.new_state("groq", "openai/gpt-oss-20b"), credential_fingerprint=provider_bank._credential_fingerprint("groq")),
                provider_bank._model_state_key("groq", "openai/gpt-oss-120b", provider_bank._credential_fingerprint("groq") or "unconfigured"): dict(provider_bank.new_state("groq", "openai/gpt-oss-120b"), credential_fingerprint=provider_bank._credential_fingerprint("groq")),
            },
            "quality": {},
            "provider_cursor": 0,
            "model_cursors": {},
        }
        message = (
            "Error code: 429 - Rate limit reached for model "
            "`openai/gpt-oss-20b` on tokens per day (TPD). "
            "Please try again in 9m47.088s."
        )
        exc = provider_bank.ProviderCallError(message, "groq", "openai/gpt-oss-20b")
        with patch.object(provider_bank, "_STATE", state), \
             patch.object(provider_bank, "_persist_shared_state"), \
             patch("provider_bank.time.time", return_value=1000.0):
            provider_bank._failure(exc, "groq", "openai/gpt-oss-20b")
        limited = next(value for value in state["models"].values() if value["model"] == "openai/gpt-oss-20b")
        sibling = next(value for value in state["models"].values() if value["model"] == "openai/gpt-oss-120b")
        self.assertEqual(limited["category"], "rate_limited")
        self.assertAlmostEqual(limited["cooldown_until"], 1587.088, places=3)
        self.assertEqual(sibling["state"], "healthy")
        self.assertEqual(sibling["category"], "")

    def test_provider_gateway_uses_shared_parser_for_fenced_json(self):
        def fake_route(**kwargs):
            parsed = kwargs["parse"]('```json\n{"response":"A complete response."}\n```')
            return {
                "parsed": parsed,
                "provider": "workers_ai",
                "model": "@cf/meta/llama-3.3-70b-instruct-fp8-fast",
                "preference_order": [],
                "_provider_invocation_id": "health-json-attempt",
                "provider_transport_evidence": _synthetic_transport_evidence(
                    {"response": "A complete response."},
                    '```json\n{"response":"A complete response."}\n```',
                    "health-json-attempt",
                ),
            }

        with patch.object(provider_gateway_service, "provider_bank_route", side_effect=fake_route):
            result = provider_gateway_service.execute(
                operation="hrn_relational",
                messages=[{"role": "user", "content": "Return a JSON response."}],
                max_tokens=300,
                use_core=object(),
            )
        self.assertTrue(result["ok"])
        self.assertEqual(result["result"]["response"], "A complete response.")

    def test_cloudflare_credentials_trim_whitespace(self):
        with patch.dict("os.environ", {
            "CLOUDFLARE_API_TOKEN": "  token-value\n",
            "CLOUDFLARE_ACCOUNT_ID": " account-id ",
        }, clear=False):
            token, account = provider_bank._cloudflare_credentials()
        self.assertEqual(token, "token-value")
        self.assertEqual(account, "account-id")

    def test_workers_ai_model_path_preserves_route_segments(self):
        url = provider_bank._workers_url("account-id", "@cf/zai-org/glm-4.7-flash")
        self.assertEqual(
            url,
            "https://api.cloudflare.com/client/v4/accounts/account-id/ai/run/@cf/zai-org/glm-4.7-flash",
        )

    def test_workers_ai_account_id_is_encoded_as_one_path_segment(self):
        url = provider_bank._workers_url("account/id", "@cf/google/gemma-4-26b-a4b-it")
        self.assertIn(
            "/accounts/account%2Fid/ai/run/@cf/google/gemma-4-26b-a4b-it",
            url,
        )

    def test_workers_ai_extracts_openai_compatible_message_content(self):
        self.assertEqual(
            provider_bank._workers_extract_text({"choices": [{"message": {"content": "A useful response."}}]}),
            "A useful response.",
        )

    def test_workers_ai_extracts_nested_text_chunks(self):
        self.assertEqual(
            provider_bank._workers_extract_text({"response": [{"text": "First"}, {"text": "Second"}]}),
            "First\\nSecond",
        )

    def test_workers_ai_empty_response_diagnostic_contains_shape_only(self):
        diagnostic = provider_bank._workers_response_diagnostic({"result": {"response": "", "metadata": {"x": 1}}})
        self.assertEqual(diagnostic["response_chars"], 0)
        self.assertEqual(diagnostic["result_keys"], ["metadata", "response"])
        self.assertNotIn("A useful response.", str(diagnostic))

    def test_workers_ai_fast_fallback_has_json_composition_capabilities(self):
        capabilities = provider_bank._capabilities(
            "workers_ai", "@cf/meta/llama-3.3-70b-instruct-fp8-fast"
        )
        self.assertTrue({
            "json_object", "json_schema_best_effort", "text_generation",
            "long_context", "composition", "relational_analysis", "low_latency",
        }.issubset(capabilities))

    def test_workers_ai_fast_fallback_is_retained_with_explicit_model_list(self):
        from types import SimpleNamespace
        with patch.dict("os.environ", {
            "CLOUDFLARE_API_TOKEN": "token",
            "CLOUDFLARE_ACCOUNT_ID": "account",
            "USE_WORKERS_AI_MODELS": "@cf/google/gemma-4-26b-a4b-it,@cf/zai-org/glm-4.7-flash",
        }, clear=True):
            configured = provider_bank._configured(SimpleNamespace(get_live_groq_models=lambda: []))
        self.assertEqual(configured["workers_ai"], [
            "@cf/google/gemma-4-26b-a4b-it",
            "@cf/zai-org/glm-4.7-flash",
            "@cf/meta/llama-3.3-70b-instruct-fp8-fast",
        ])

    def test_workers_ai_disables_gemma_thinking_for_latency(self):
        with patch.object(provider_bank, "_http_json", return_value={"result": {"response": "ok"}}) as request:
            result = provider_bank._workers(
                "token", "account-id", "@cf/google/gemma-4-26b-a4b-it",
                [{"role": "user", "content": "Return ok"}], 40,
            )
        self.assertEqual(result, "ok")
        self.assertEqual(request.call_args.args[2]["chat_template_kwargs"], {"enable_thinking": False})

    def test_workers_ai_uses_bounded_extended_inference_timeout(self):
        with patch.object(provider_bank, "_http_json", return_value={"result": {"response": "ok"}}) as request:
            result = provider_bank._workers(
                "token", "account-id", "@cf/zai-org/glm-4.7-flash",
                [{"role": "user", "content": "Return ok"}], 40,
            )
        self.assertEqual(result, "ok")
        self.assertEqual(request.call_args.kwargs.get("timeout"), 12)

    def test_successful_shared_health_read_is_cached_briefly(self):
        with patch.object(provider_health_store, "_READ_CACHE", None), \
             patch.object(provider_health_store, "_READ_CACHE_UNTIL", 0.0), \
             patch.object(provider_health_store, "_READ_IN_FLIGHT", None), \
             patch.object(provider_health_store, "_READ_IN_FLIGHT_RESULT", None), \
             patch.object(provider_health_store, "_request", return_value={
                 "contract_version": "v1",
                 "states": {"groq:model-a": {"provider": "groq", "model": "model-a", "state": "healthy"}},
             }) as request:
            first = provider_health_store.load_remote_states()
            second = provider_health_store.load_remote_states()
        self.assertEqual(first, second)
        request.assert_called_once_with("GET")

    def test_structured_output_quarantine_is_scoped_to_operation_and_schema_mode(self):
        state = {
            "state": "open",
            "category": "structured_output_contract",
            "last_error": "json_validate_failed",
            "last_operation": "hrn_voice_repair",
            "cooldown_until": 0.0,
            "quarantine_until": time.time() + 3600,
        }
        # Both the candidate filter and the final pre-call recheck must allow
        # this text-only operation to probe after a JSON-only contract failure.
        self.assertFalse(provider_bank._blocked_for_operation(state, "hrn_voice_repair", {"mode": "text"}))
        self.assertFalse(provider_bank._blocked_for_operation(state, "hrn_voice_repair"))
        self.assertFalse(provider_bank._blocked_for_operation(state, "mini_use", None))

        json_state = dict(state, last_operation="mini_use")
        self.assertTrue(provider_bank._blocked_for_operation(json_state, "mini_use", None))

    def test_last_operation_survives_shared_health_export_and_merge(self):
        local = {
            "provider": "groq",
            "model": "openai/gpt-oss-20b",
            "state": "open",
            "category": "provider_failure",
            "last_error": "older timeout",
            "last_operation": "mini_use",
            "last_failure": 100.0,
            "last_success": 50.0,
            "cooldown_until": 200.0,
            "quarantine_until": 0.0,
        }
        remote = {
            "provider": "groq",
            "model": "openai/gpt-oss-20b",
            "state": "open",
            "category": "structured_output_contract",
            "last_error": "json_validate_failed",
            "last_operation": "hrn_voice_repair",
            "last_failure": 200.0,
            "last_success": 50.0,
            "cooldown_until": 0.0,
            "quarantine_until": 500.0,
        }
        merge_health_state(local, remote, now=300.0)
        self.assertEqual(local["last_operation"], "hrn_voice_repair")
        exported = export_health_states({"groq:openai/gpt-oss-20b": local})
        self.assertEqual(exported["groq:openai/gpt-oss-20b"]["last_operation"], "hrn_voice_repair")

    def test_nonblocking_shared_read_returns_fresh_cache_without_waiting(self):
        cached = {"groq:model-a": {"provider": "groq", "model": "model-a", "state": "healthy"}}
        with patch.object(provider_health_store, "_READ_CACHE", cached), \
             patch.object(provider_health_store, "_READ_CACHE_UNTIL", time.monotonic() + 10), \
             patch.object(provider_health_store, "_start_background_read") as schedule:
            result = load_remote_states_nonblocking()
        self.assertEqual(result, cached)
        schedule.assert_not_called()

    def test_nonblocking_shared_read_returns_stale_cache_and_schedules_refresh(self):
        cached = {"groq:model-a": {"provider": "groq", "model": "model-a", "state": "healthy"}}
        with patch.object(provider_health_store, "_READ_CACHE", cached), \
             patch.object(provider_health_store, "_READ_CACHE_UNTIL", 0.0), \
             patch.object(provider_health_store, "_start_background_read") as schedule:
            result = load_remote_states_nonblocking()
        self.assertEqual(result, cached)
        schedule.assert_called_once_with()

    def test_background_read_uses_longer_timeout_without_changing_visitor_budget(self):
        with patch.object(provider_health_store, "load_remote_states", return_value={}) as load:
            provider_health_store._background_read_worker()
        load.assert_called_once_with(timeout=BACKGROUND_TIMEOUT_SECONDS)
        self.assertLessEqual(TIMEOUT_SECONDS, 0.3)
        self.assertEqual(BACKGROUND_TIMEOUT_SECONDS, 1.5)

    def test_async_shared_write_coalesces_latest_snapshot(self):
        class RunningThread:
            def is_alive(self):
                return True

        first = {"groq:model-a": {"provider": "groq", "model": "model-a", "state": "open"}}
        latest = {"groq:model-b": {"provider": "groq", "model": "model-b", "state": "healthy"}}
        with patch.object(provider_health_store, "_BACKGROUND_WRITE_THREAD", RunningThread()), \
             patch.object(provider_health_store, "_BACKGROUND_WRITE_PENDING", None), \
             patch.object(provider_health_store, "_BACKGROUND_WRITE_RETRY_AFTER", 0.0):
            self.assertTrue(save_remote_states_async(first))
            self.assertTrue(save_remote_states_async(latest))
            self.assertEqual(provider_health_store._BACKGROUND_WRITE_PENDING, latest)

    def test_background_write_uses_longer_timeout_outside_visitor_request(self):
        payload = {"groq:model-a": {"provider": "groq", "model": "model-a", "state": "healthy"}}
        with patch.object(provider_health_store, "_BACKGROUND_WRITE_PENDING", payload), \
             patch.object(provider_health_store, "_BACKGROUND_WRITE_THREAD", None), \
             patch.object(provider_health_store, "_BACKGROUND_WRITE_RETRY_AFTER", 0.0), \
             patch.object(provider_health_store, "_BACKGROUND_WRITE_LAST_OK", None), \
             patch.object(provider_health_store, "_BACKGROUND_WRITE_LAST_AT", 0.0), \
             patch.object(provider_health_store, "save_remote_states", return_value=True) as save:
            provider_health_store._background_write_worker()
        save.assert_called_once_with(payload, timeout=BACKGROUND_TIMEOUT_SECONDS)

    def test_concurrent_cold_reads_share_one_bridge_attempt(self):
        with patch.object(provider_health_store, "_READ_CACHE", None), \
             patch.object(provider_health_store, "_READ_CACHE_UNTIL", 0.0), \
             patch.object(provider_health_store, "_READ_IN_FLIGHT", None), \
             patch.object(provider_health_store, "_READ_IN_FLIGHT_RESULT", None), \
             patch.object(provider_health_store, "_request", side_effect=lambda method: (
                 time.sleep(0.05) or {
                     "contract_version": "v1",
                     "states": {"groq:model-a": {"provider": "groq", "model": "model-a", "state": "healthy"}},
                 }
             )) as request:
            results = []
            threads = [threading.Thread(target=lambda: results.append(provider_health_store.load_remote_states())) for _ in range(8)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
        request.assert_called_once_with("GET")
        self.assertEqual(len(results), 8)
        self.assertTrue(all(result and "groq:model-a" in result for result in results))

    def test_missing_credentials_fails_closed_without_network(self):
        with patch("provider_health_store._configuration", return_value=("", "")):
            self.assertFalse(save_remote_states({}))


if __name__ == "__main__":
    unittest.main()
