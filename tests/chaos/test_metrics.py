import pytest

from automation.chaos.metrics import RecoveryMetrics


def test_recovery_metrics():
    metrics = RecoveryMetrics(
        scenario="nginx_stop",
        hostname="phoenixops-web-1",
        fault_injected_at="2026-12-03T10:00:00Z",
        failure_detected_at="2026-12-03T10:00:20Z",
        hard_failure_at="2026-12-03T10:02:20Z",
        command_dispatched_at="2026-12-03T10:02:21Z",
        recovery_verified_at="2026-12-03T10:02:31Z",
        success=True,
        attempts=1,
    )

    result = metrics.calculate()

    assert result["detection_time_seconds"] == 20
    assert result["recovery_time_seconds"] == 151
    assert result["confirmation_time_seconds"] == 120
    assert result["dispatch_delay_seconds"] == 1
    assert result["remediation_duration_seconds"] == 10


def test_missing_timestamps():
    metrics = RecoveryMetrics(
        scenario="nginx_stop",
        hostname="phoenixops-web-1",
        fault_injected_at="2026-12-03T10:00:00Z",
    )

    result = metrics.calculate()

    assert result["detection_time_seconds"] is None
    assert result["recovery_time_seconds"] is None


def test_invalid_timestamp_sequence():
    with pytest.raises(ValueError):
        RecoveryMetrics.duration(
            "2026-12-03T10:01:00Z",
            "2026-12-03T10:00:00Z",
        )


def test_result_serialization():
    metrics = RecoveryMetrics(
        scenario="nginx_stop",
        hostname="phoenixops-web-1",
        fault_injected_at="2026-12-03T10:00:00Z",
    )

    result = metrics.to_dict()

    assert result["scenario"] == "nginx_stop"
    assert result["success"] is False
    assert result["recovery_mode"] == "event_driven"
    assert "recovery_time_seconds" in result