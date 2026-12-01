from pathlib import Path


def test_safety_production_monitor_discovers_route_and_logs_safe_readiness_fields():
    workflow = (
        Path(__file__).parents[1]
        / ".github"
        / "workflows"
        / "safety-production-readiness.yml"
    ).read_text(encoding="utf-8")
    assert 'cron: "*/10 * * * *"' in workflow
    assert "BASE_URL: https://living-archive-backend.onrender.com" in workflow
    assert "BASE_URL: https://living-archive-backend-mirror.onrender.com" in workflow
    assert "/openapi.json" in workflow
    assert 'path.endswith("/safety/readiness")' in workflow
    assert "except urllib.error.HTTPError as exc" in workflow
    for field in (
        "safety_execution_ready",
        "deterministic_safety_loaded",
        "authenticated_continuity_available",
        "token_round_trip",
        "emergency_intelligence_reachability",
        "readiness_path",
        "not_probed",
    ):
        assert field in workflow
    assert "SAFETY_SESSION_SECRET" not in workflow
    assert "secret material" in workflow


def test_mirror_is_not_woken_by_the_recurring_primary_monitor():
    workflow = (
        Path(__file__).parents[1]
        / ".github"
        / "workflows"
        / "safety-production-readiness.yml"
    ).read_text(encoding="utf-8")
    mirror_job = workflow.split("  mirror-readiness:", 1)[1]
    assert "needs: primary-readiness" in mirror_job
    assert "github.event_name == 'push' || github.event_name == 'workflow_dispatch'" in mirror_job
    assert "needs.primary-readiness.result == 'success'" in mirror_job
    assert "schedule" not in mirror_job


def test_cross_instance_probe_runs_after_independent_primary_and_mirror_readiness():
    workflow = (
        Path(__file__).parents[1]
        / ".github"
        / "workflows"
        / "safety-production-readiness.yml"
    ).read_text(encoding="utf-8")
    assert "  cross-instance-verification:" in workflow
    cross_job = workflow.split("  cross-instance-verification:", 1)[1]
    assert "needs: [primary-readiness, mirror-readiness]" in cross_job
    assert "if: github.event_name == 'workflow_dispatch'" in cross_job
    assert "needs.primary-readiness.result == 'success'" in cross_job
    assert "needs.mirror-readiness.result == 'success'" in cross_job
    assert "Verify Primary-issued synthetic Safety session on Mirror" in cross_job
    assert "secrets.SAFETY_PROBE_TRIGGER_SECRET" in cross_job
    assert "cross_instance_verification" in cross_job
    assert "not_configured" in cross_job
    assert 'raise SystemExit("Cross-instance verification is not configured.")' in cross_job
    assert "SAFETY_SESSION_SECRET" not in workflow
    assert workflow.index("Discover and probe Primary application readiness") < workflow.index(
        "Discover and probe Mirror recovery readiness"
    ) < workflow.index("Verify Primary-issued synthetic Safety session on Mirror")
    mirror_job = workflow.split("  mirror-readiness:", 1)[1].split(
        "  cross-instance-verification:", 1
    )[0]
    assert "needs: primary-readiness" in mirror_job
    assert "cross-instance-verification" not in mirror_job
