import json

import pytest

from automation.chaos.correlation import (
    IncidentCorrelator,
    IncidentCorrelationError,
)


@pytest.fixture
def events():
    result = []

    for name, timestamp in [
        (
            "FAILURE_DETECTED",
            "2026-12-03T10:02:00Z",
        ),
        (
            "COMMAND_DISPATCHED",
            "2026-12-03T10:02:01Z",
        ),
        (
            "RECOVERY_VERIFIED",
            "2026-12-03T10:02:15Z",
        ),
    ]:
        result.append({
            "event": name,
            "timestamp": timestamp,
            "hostname": "phoenixops-web-1",
            "failure_type": "http_availability",
            "incident_id": "incident-001",
        })

    return result


def write_events(path, events):
    path.write_text(
        "".join(
            json.dumps(event) + "\n"
            for event in events
        ),
        encoding="utf-8",
    )


def correlate(path):
    return IncidentCorrelator(path).correlate(
        hostname="phoenixops-web-1",
        failure_type="http_availability",
        fault_injected_at="2026-12-03T10:00:00Z",
    )


def test_successful_correlation(tmp_path, events):
    path = tmp_path / "incidents.jsonl"
    write_events(path, events)

    result = correlate(path)

    assert result["success"] is True
    assert result["incident_id"] == "incident-001"
    assert result["attempts"] == 1
    assert result["recovery_verified_at"] == (
        "2026-12-03T10:02:15Z"
    )


def test_incomplete_incident(tmp_path, events):
    path = tmp_path / "incidents.jsonl"
    write_events(path, events[:2])

    assert correlate(path) is None


def test_unrelated_host(tmp_path, events):
    path = tmp_path / "incidents.jsonl"

    for event in events:
        event["hostname"] = "phoenixops-web-2"

    write_events(path, events)

    assert correlate(path) is None


def test_old_incident(tmp_path, events):
    path = tmp_path / "incidents.jsonl"

    for event in events:
        event["timestamp"] = "2026-12-02T10:00:00Z"

    write_events(path, events)

    assert correlate(path) is None


def test_missing_log(tmp_path):
    with pytest.raises(IncidentCorrelationError):
        correlate(tmp_path / "missing.jsonl")


def test_malformed_log_line(tmp_path, events):
    path = tmp_path / "incidents.jsonl"
    write_events(path, events)

    with path.open("a", encoding="utf-8") as file:
        file.write("invalid-json\n")

    assert correlate(path)["success"] is True


def test_ambiguous_incidents(tmp_path, events):
    path = tmp_path / "incidents.jsonl"

    duplicate = [
        dict(event, incident_id="incident-002")
        for event in events
    ]

    write_events(path, events + duplicate)

    with pytest.raises(IncidentCorrelationError):
        correlate(path)


def test_invalid_event_order(tmp_path, events):
    path = tmp_path / "incidents.jsonl"

    events[2]["timestamp"] = (
        "2026-12-03T10:01:00Z"
    )

    write_events(path, events)

    with pytest.raises(IncidentCorrelationError):
        correlate(path)