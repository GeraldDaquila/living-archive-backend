"""Bounded provider quota admission for USE inference calls.

This layer limits in-flight work per provider/model and optionally enforces
operator-configured RPM, TPM, and TPD budgets. It is deliberately fail-fast:
a saturated lane is skipped in favor of an independent provider instead of
creating an unbounded queue or retry storm.

State is process-local. Cross-instance cooldown/health sharing remains owned by
provider_health_store; globally atomic quota reservations require a shared
reservation primitive and are not falsely claimed by this module.
"""
from __future__ import annotations

import json
import os
import threading
from time import monotonic as _monotonic
from typing import Any

CONTRACT_VERSION = "v1"
_LOCK = threading.RLock()
_BUCKETS: dict[str, dict[str, float]] = {}
_ACTIVE_PROVIDER: dict[str, int] = {}
_ACTIVE_MODEL: dict[str, int] = {}
_COUNTERS = {
    "admitted": 0,
    "rejected_concurrency": 0,
    "rejected_rpm": 0,
    "rejected_tpm": 0,
    "rejected_tpd": 0,
    "released": 0,
}


class QuotaAdmissionDenied(RuntimeError):
    """A local admission limit rejected work before it reached the provider."""

    def __init__(
        self,
        provider: str,
        model: str,
        reason: str,
        retry_after: float = 1.0,
        *,
        budget_kind: str | None = None,
        budget_limit: int | None = None,
        request_cost: float | None = None,
        budget_period_seconds: float | None = None,
    ):
        super().__init__(f"provider admission denied: {reason}")
        self.provider = provider
        self.model = model
        self.reason = reason
        self.retry_after = max(0.1, float(retry_after))
        self.budget_kind = budget_kind
        self.budget_limit = budget_limit
        self.request_cost = request_cost
        self.budget_period_seconds = budget_period_seconds


def _int_env(name: str, default: int, minimum: int = 1, maximum: int = 1_000_000) -> int:
    try:
        value = int(str(os.getenv(name, "") or default).strip())
    except (TypeError, ValueError):
        value = default
    return max(minimum, min(maximum, value))


def _slug(value: str) -> str:
    return "".join(char if char.isalnum() else "_" for char in str(value).upper()).strip("_")


def estimate_input_tokens(messages: Any) -> int:
    """Conservative input estimate: roughly one token per four UTF-8-ish chars."""
    try:
        rendered = json.dumps(messages, ensure_ascii=False, separators=(",", ":"), default=str)
    except (TypeError, ValueError):
        rendered = str(messages)
    return max(1, (len(rendered) + 3) // 4)


def estimate_output_tokens(output: Any) -> int:
    """Conservative output estimate when provider usage metadata is unavailable."""
    usage = getattr(output, "completion_tokens", None)
    try:
        if usage is not None and int(usage) > 0:
            return int(usage)
    except (TypeError, ValueError):
        pass
    rendered = str(output or "")
    return max(1, (len(rendered) + 2) // 3)


def estimate_tokens(messages: Any, max_tokens: int) -> int:
    """Conservative reservation for input plus maximum completion allowance."""
    return estimate_input_tokens(messages) + max(1, int(max_tokens or 1))


def _bucket_check(key: str, limit: int, cost: float, period: float, now: float) -> tuple[bool, float]:
    bucket = _BUCKETS.get(key)
    if bucket is None:
        bucket = {"tokens": float(limit), "updated": now}
        _BUCKETS[key] = bucket
    elapsed = max(0.0, now - float(bucket["updated"]))
    bucket["tokens"] = min(float(limit), float(bucket["tokens"]) + elapsed * float(limit) / period)
    bucket["updated"] = now
    if cost > limit:
        return False, period
    if bucket["tokens"] + 1e-9 < cost:
        wait = (cost - bucket["tokens"]) * period / float(limit)
        return False, max(0.1, wait)
    return True, 0.0


def _bucket_consume(key: str, cost: float) -> None:
    _BUCKETS[key]["tokens"] = max(0.0, float(_BUCKETS[key]["tokens"]) - float(cost))


class Reservation:
    def __init__(
        self,
        provider: str,
        model: str,
        token_estimate: int,
        reserved_output_tokens: int,
        bucket_reservations: list[tuple[str, str, int, float]],
    ):
        self.provider = provider
        self.model = model
        self.token_estimate = int(token_estimate)
        self.reserved_output_tokens = max(1, int(reserved_output_tokens))
        self._bucket_reservations = list(bucket_reservations)
        self._released = False
        self._settled = False

    def settle_output(self, output: Any) -> None:
        """Refund only the unused completion reservation after a successful call."""
        if self._settled:
            return
        actual_output_tokens = estimate_output_tokens(output)
        refund = max(0, self.reserved_output_tokens - actual_output_tokens)
        with _LOCK:
            if refund:
                now = _monotonic()
                for bucket_key, kind, limit, period in self._bucket_reservations:
                    if kind not in ("tpm", "tpd", "model_tpm"):
                        continue
                    bucket = _BUCKETS.get(bucket_key)
                    if bucket is None:
                        continue
                    elapsed = max(0.0, now - float(bucket["updated"]))
                    bucket["tokens"] = min(
                        float(limit),
                        float(bucket["tokens"]) + elapsed * float(limit) / float(period),
                    )
                    bucket["updated"] = now
                    bucket["tokens"] = min(float(limit), float(bucket["tokens"]) + refund)
            self._settled = True

    def release(self) -> None:
        if self._released:
            return
        with _LOCK:
            _ACTIVE_PROVIDER[self.provider] = max(0, _ACTIVE_PROVIDER.get(self.provider, 1) - 1)
            _ACTIVE_MODEL[self.provider + ":" + self.model] = max(
                0, _ACTIVE_MODEL.get(self.provider + ":" + self.model, 1) - 1
            )
            self._released = True
            _COUNTERS["released"] += 1

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.release()
        return False


def reserve(provider: str, model: str, messages: Any, max_tokens: int) -> Reservation:
    """Admit one call atomically or fail fast without poisoning provider health."""
    provider = str(provider or "").strip().lower()
    model = str(model or "").strip()
    if not provider or not model:
        raise QuotaAdmissionDenied(provider, model, "invalid_lane", 1.0)
    input_estimate = estimate_input_tokens(messages)
    reserved_output_tokens = max(1, int(max_tokens or 1))
    estimate = input_estimate + reserved_output_tokens
    provider_key = provider
    model_key = provider + ":" + model
    provider_slug = _slug(provider)
    model_slug = _slug(model)
    now = _monotonic()

    with _LOCK:
        max_provider = _int_env("USE_QUOTA_MAX_INFLIGHT_PROVIDER", 3)
        max_model = _int_env("USE_QUOTA_MAX_INFLIGHT_MODEL", 2)
        if _ACTIVE_PROVIDER.get(provider_key, 0) >= max_provider:
            _COUNTERS["rejected_concurrency"] += 1
            raise QuotaAdmissionDenied(provider, model, "provider_concurrency_cap", 1.0)
        if _ACTIVE_MODEL.get(model_key, 0) >= max_model:
            _COUNTERS["rejected_concurrency"] += 1
            raise QuotaAdmissionDenied(provider, model, "model_concurrency_cap", 1.0)

        # Provider-account budgets are shared by all configured models of that
        # provider within this process. Model-specific token budgets can be
        # layered on top where a provider publishes per-model limits.
        budgets = (
            ("rpm", f"USE_QUOTA_{provider_slug}_RPM", 60.0, 1.0),
            ("tpm", f"USE_QUOTA_{provider_slug}_TPM", 60.0, float(estimate)),
            ("tpd", f"USE_QUOTA_{provider_slug}_TPD", 86400.0, float(estimate)),
        )
        planned_buckets = []
        for kind, env_name, period, cost in budgets:
            raw = str(os.getenv(env_name) or "").strip()
            if not raw:
                continue
            try:
                limit = int(raw)
            except ValueError:
                continue
            if limit <= 0:
                continue
            bucket_key = provider_key + ":" + kind
            ok, retry_after = _bucket_check(bucket_key, limit, cost, period, now)
            if not ok:
                counter = "rejected_" + kind
                _COUNTERS[counter] += 1
                raise QuotaAdmissionDenied(
                    provider,
                    model,
                    kind + "_budget_exhausted",
                    retry_after,
                    budget_kind=kind,
                    budget_limit=limit,
                    request_cost=cost,
                    budget_period_seconds=period,
                )
            planned_buckets.append((bucket_key, cost, kind, limit, period))

        model_tpm_name = f"USE_QUOTA_{provider_slug}_{model_slug}_TPM"
        raw_model_tpm = str(os.getenv(model_tpm_name) or "").strip()
        if raw_model_tpm:
            try:
                model_tpm = int(raw_model_tpm)
            except ValueError:
                model_tpm = 0
            if model_tpm > 0:
                model_bucket_key = model_key + ":tpm"
                ok, retry_after = _bucket_check(model_bucket_key, model_tpm, float(estimate), 60.0, now)
                if not ok:
                    _COUNTERS["rejected_tpm"] += 1
                    raise QuotaAdmissionDenied(
                        provider,
                        model,
                        "model_tpm_budget_exhausted",
                        retry_after,
                        budget_kind="model_tpm",
                        budget_limit=model_tpm,
                        request_cost=float(estimate),
                        budget_period_seconds=60.0,
                    )
                planned_buckets.append((model_bucket_key, float(estimate), "model_tpm", model_tpm, 60.0))

        # Commit all token-bucket deductions only after every budget check passes.
        for bucket_key, cost, _kind, _limit, _period in planned_buckets:
            _bucket_consume(bucket_key, cost)

        _ACTIVE_PROVIDER[provider_key] = _ACTIVE_PROVIDER.get(provider_key, 0) + 1
        _ACTIVE_MODEL[model_key] = _ACTIVE_MODEL.get(model_key, 0) + 1
        _COUNTERS["admitted"] += 1
    bucket_reservations = [
        (bucket_key, kind, int(limit), float(period))
        for bucket_key, _cost, kind, limit, period in planned_buckets
    ]
    return Reservation(provider, model, estimate, reserved_output_tokens, bucket_reservations)


def snapshot() -> dict[str, Any]:
    with _LOCK:
        return {
            "contract_version": CONTRACT_VERSION,
            "scope": "process_local_admission_with_optional_provider_and_model_budgets",
            "cross_instance_atomic_reservations": False,
            "defaults": {
                "max_inflight_per_provider": _int_env("USE_QUOTA_MAX_INFLIGHT_PROVIDER", 3),
                "max_inflight_per_model": _int_env("USE_QUOTA_MAX_INFLIGHT_MODEL", 2),
            },
            "configured_budgets": {
                key: int(value)
                for key, value in os.environ.items()
                if key.startswith("USE_QUOTA_") and value.strip().isdigit()
            },
            "active_provider_calls": dict(_ACTIVE_PROVIDER),
            "active_model_calls": dict(_ACTIVE_MODEL),
            "counters": dict(_COUNTERS),
        }


def tpm_admission_headroom(provider: str, model: str, messages: Any, max_tokens: int) -> dict[str, Any] | None:
    """Return current TPM admission constraints without consuming quota.

    This is an advisory route preflight only. reserve() remains the atomic
    admission authority and rechecks every limit immediately before transport.
    Provider-account depletion blocks every model on that provider; model TPM
    depletion blocks only the named model.
    """
    provider = str(provider or "").strip().lower()
    model = str(model or "").strip()
    if not provider or not model:
        return None
    provider_slug = _slug(provider)
    model_slug = _slug(model)
    estimate = estimate_tokens(messages, max_tokens)
    now = _monotonic()
    checks = [
        ("provider", provider + ":tpm", f"USE_QUOTA_{provider_slug}_TPM", 60.0),
        ("model", provider + ":" + model + ":tpm", f"USE_QUOTA_{provider_slug}_{model_slug}_TPM", 60.0),
    ]
    with _LOCK:
        for scope, bucket_key, env_name, period in checks:
            raw = str(os.getenv(env_name) or "").strip()
            try:
                limit = int(raw)
            except (TypeError, ValueError):
                continue
            if limit <= 0:
                continue
            bucket = _BUCKETS.get(bucket_key)
            if bucket is None:
                available = float(limit)
            else:
                elapsed = max(0.0, now - float(bucket.get("updated", now)))
                available = min(
                    float(limit),
                    float(bucket.get("tokens", limit)) + elapsed * float(limit) / period,
                )
            if estimate > limit or available + 1e-9 < estimate:
                retry_after = (
                    period if estimate > limit
                    else max(0.1, (estimate - available) * period / float(limit))
                )
                return {
                    "scope": scope,
                    "reason": "request_exceeds_budget" if estimate > limit else "tpm_bucket_depleted",
                    "budget_limit": limit,
                    "request_estimate": estimate,
                    "available_tokens": int(available),
                    "retry_after_seconds": round(retry_after, 3),
                }
    return None


def _reset_for_tests() -> None:
    """Reset module-local state; test-only helper."""
    with _LOCK:
        _BUCKETS.clear()
        _ACTIVE_PROVIDER.clear()
        _ACTIVE_MODEL.clear()
        for key in _COUNTERS:
            _COUNTERS[key] = 0


def provider_input_exceeds_tpm_budget(provider: str, messages: Any) -> dict[str, int] | None:
    """Return a provider-wide TPM impossibility before routing a model attempt.

    This is deliberately only a necessary-condition preflight: it excludes a
    provider only when the estimated input alone exceeds its configured account
    TPM limit. Output reservations, current bucket depletion, concurrency, and
    model-specific limits remain enforced atomically by reserve().
    """
    provider_slug = _slug(str(provider or "").strip().lower())
    if not provider_slug:
        return None
    raw_limit = str(os.getenv(f"USE_QUOTA_{provider_slug}_TPM") or "").strip()
    try:
        limit = int(raw_limit)
    except (TypeError, ValueError):
        return None
    if limit <= 0:
        return None
    input_estimate = estimate_input_tokens(messages)
    if input_estimate <= limit:
        return None
    return {"budget_limit": limit, "input_estimate": input_estimate}
