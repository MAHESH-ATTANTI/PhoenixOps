import json

import pytest

from automation.chaos.correlation import (
    IncidentCorrelator,
    IncidentCorrelationError,
)


def make_events(failure_type, incident_id):
    return [
        {
            "event": name,
            "timestamp": timestamp,
            "hostname": "phoenixops-web-1",
            "failure_type": failure_type,
            "incident_id": incident_id,
        }
        for name, timestamp in [
            (
                "FAILURE_DETECTED",
                "2026-12-03T09:44:35Z",
            ),
            (
                "COMMAND_DISPATCHED",
                "2026-12-03T09:44:36Z",
            ),
            (
                "RECOVERY_VERIFIED",
                "2026-12-03T09:44:50Z",
            ),
        ]
    ]


def write_log(tmp_path, events):
    path = tmp_path / "incidents.jsonl"

    path.write_text(
        "".join(
            json.dumps(event) + "\n"
            for event in events
        ),
        encoding="utf-8",
    )

    return path


def correlate(path, failure_type="http_availability"):
    return IncidentCorrelator(path).correlate(
        hostname="phoenixops-web-1",
        failure_type=failure_type,
        fault_injected_at="2026-12-03T09:42:18Z",
    )


def test_content_handler_recovers_availability(tmp_path):
    events = make_events(
        "http_content_drift",
        "content-incident",
    )

    path = write_log(tmp_path, events)

    result = correlate(path)

    assert result["success"] is True
    assert result["actual_failure_type"] == "http_content_drift"


def test_duplicate_handler_skipped(tmp_path):
    successful = make_events(
        "http_content_drift",
        "content-incident",
    )

    skipped = make_events(
        "http_availability",
        "availability-incident",
    )[:1]

    skipped.append(
        dict(
            skipped[0],
            event="REMEDIATION_SKIPPED",
        )
    )

    path = write_log(
        tmp_path,
        successful + skipped,
    )

    result = correlate(path)

    assert result["incident_id"] == "content-incident"
    assert result["attempts"] == 1


def test_multiple_successful_incidents_rejected(tmp_path):
    events = make_events(
        "http_content_drift",
        "content-incident",
    ) + make_events(
        "http_availability",
        "availability-incident",
    )

    path = write_log(tmp_path, events)

    with pytest.raises(IncidentCorrelationError):
        correlate(path)


def test_unrelated_failure_rejected(tmp_path):
    events = make_events(
        "high_cpu",
        "cpu-incident",
    )

    path = write_log(tmp_path, events)

    assert correlate(path) is None


def test_content_scenario_remains_strict(tmp_path):
    events = make_events(
        "http_availability",
        "availability-incident",
    )

    path = write_log(tmp_path, events)

    assert correlate(path, "http_content_drift") is None