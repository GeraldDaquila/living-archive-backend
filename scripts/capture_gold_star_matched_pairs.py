    if operation_limit > 0:
        model_limit = min(model_limit, operation_limit) if model_limit > 0 else operation_limit
    return min(effective, model_limit) if model_limit > 0 else effective


def _http_receipt_capture_lane_supported(provider: str, model: str) -> bool:
    """Capture requires Provider Bank's declared shared-HTTP receipt capability."""
    if not str(provider or "").strip() or not str(model or "").strip():
        return False
    from provider_bank import transport_evidence_mode

    return transport_evidence_mode(provider, model) == "shared_http_json_receipt"


def _generation_config_for_lane(provider: str, model: str, arm_state: dict, inter_call_delay_seconds: float) -> dict:
    """Fingerprint the effective provider payload settings, not another lane's defaults."""
    common = {