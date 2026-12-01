"""Non-secret readiness contract for Primary-first Safety continuity."""
from __future__ import annotations

import os
from typing import Any


def build_safety_readiness_snapshot() -> dict[str, Any]:
    """Check deterministic safety and authenticated continuity without network I/O.

    Emergency Intelligence configuration is reported separately. Its live
    reachability is deliberately not probed by this low-latency readiness route.
    """
    from safety_intelligence import safety_intelligence_snapshot
    from safety_session import (
        issue_safety_session,
        safety_session_snapshot,
        verify_safety_session,
    )

    intelligence = safety_intelligence_snapshot()
    session = safety_session_snapshot()
    probe_token = issue_safety_session(
        state="readiness_probe",
        question="Safety readiness self-test.",
        request_id="internal-readiness-probe",
    )
    verified = verify_safety_session(probe_token) if probe_token else None
    session_round_trip = verified == {
        "state": "readiness_probe",
        "question": "Safety readiness self-test.",
    }
    state_machine_loaded = bool(
        intelligence.get("standalone_safety_state_machine")
    )
    session_ready = bool(session.get("available") and session_round_trip)

    emergency_endpoint = str(
        os.getenv("EMERGENCY_INTELLIGENCE_ENDPOINT")
        or intelligence.get("emergency_intelligence_endpoint")
        or ""
    ).strip()
    emergency_configured = bool(emergency_endpoint)

    safety_ready = state_machine_loaded and session_ready
    return {
        "contract_version": "v1",
        "status": "ready" if safety_ready else "not_ready",
        "safety_execution_ready": safety_ready,
        "deterministic_safety": {
            "loaded": state_machine_loaded,
            "contract_version": intelligence.get("contract_version"),
            "retrieval_bypassed": bool(intelligence.get("retrieval_bypassed")),
            "ordinary_hrn_composition_bypassed": bool(
                intelligence.get("ordinary_hrn_composition_bypassed")
            ),
        },
        "authenticated_continuity": {
            "available": bool(session.get("available")),
            "token_round_trip": session_round_trip,
            "contract_version": session.get("contract_version"),
            "ttl_seconds": session.get("ttl_seconds"),
            "stores_visitor_text": bool(session.get("stores_visitor_text")),
        },
        "emergency_intelligence": {
            "configured": emergency_configured,
            "endpoint": emergency_endpoint,
            "resource_owner": intelligence.get("resource_owner"),
            "reachability": "not_probed",
        },
    }
