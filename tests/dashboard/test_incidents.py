import json

from dashboard.services.incidents import (
    read_events,
    group_incidents,
    get_incident_history,
)


def make_event(
    event="FAILURE_DETECTED",
    timestamp="2026-12-03T10:00:00Z",
):
    return {
        "project": "PhoenixOps",
        "environment": "dev",
        "incident_id": "incident-001",
        "hostname": "phoenixops-web-1",
        "service": "HTTP Availability",
        "failure_type": "http_availability",
        "timestamp": timestamp,
        "event": event,
        "level": "INFO",
        "details": {
            "internal_data": "not-for-dashboard"
        },
    }


def write_events(tmp_path, events):
    path = tmp_path / "incidents.jsonl"

    path.write_text(
        "".join(
            json.dumps(event) + "\n"
            for event in events
        ),
        encoding="utf-8",
    )

    return path


def test_read_events(tmp_path):
    path = write_events(
        tmp_path,
        [make_event()],
    )

    result = read_events(path)

    assert result["available"] is True
    assert len(result["events"]) == 1


def test_sensitive_details_excluded(tmp_path):
    path = write_events(
        tmp_path,
        [make_event()],
    )

    result = read_events(path)

    assert "details" not in result["events"][0]


def test_recovered_incident():
    result = group_incidents([
        make_event(),
        make_event(
            "RECOVERY_VERIFIED",
            "2026-12-03T10:02:00Z",
        ),
    ])

    assert len(result) == 1
    assert result[0]["status"] == "recovered"
    assert result[0]["event_count"] == 2


def test_escalated_incident():
    result = group_incidents([
        make_event("ESCALATION_REQUIRED")
    ])

    assert result[0]["status"] == "escalated"


def test_missing_incident_log(tmp_path):
    result = get_incident_history(
        tmp_path / "missing.jsonl"
    )

    assert result["available"] is False
    assert result["incidents"] == []


def test_malformed_record(tmp_path):
    path = tmp_path / "incidents.jsonl"

    path.write_text(
        "invalid-json\n"
        + json.dumps(make_event())
        + "\n",
        encoding="utf-8",
    )

    result = read_events(path)

    assert result["invalid_records"] == 1
    assert len(result["events"]) == 1


def test_partial_record(tmp_path):
    path = write_events(
        tmp_path,
        [make_event()],
    )

    with path.open("a", encoding="utf-8") as file:
        file.write('{"incomplete":')

    result = read_events(path)

    assert len(result["events"]) == 1


def test_dispatched_unverified():
    result = group_incidents([
        make_event("COMMAND_DISPATCHED")
    ])

    assert result[0]["status"] == "dispatched_unverified"