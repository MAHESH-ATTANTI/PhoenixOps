import json
from datetime import datetime, timedelta

import pytest

from automation.chaos.correlation import IncidentCorrelator


FAULT_TIME = "2026-12-03T09:42:18Z"
HOSTNAME = "phoenixops-web-1"


def make_events(offsets, incident_id="incident-001"):
    start = datetime.fromisoformat(
        FAULT_TIME.replace("Z", "+00:00")
    )

    names = [
        "FAILURE_DETECTED",
        "COMMAND_DISPATCHED",
        "RECOVERY_VERIFIED",
    ]

    return [
        {
            "timestamp": (
                start + timedelta(seconds=offset)
            ).isoformat(),
            "event": name,
            "hostname": HOSTNAME,
            "failure_type": "http_availability",
            "incident_id": incident_id,
        }
        for name, offset in zip(names, offsets)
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


def correlate(path, timeout=480):
    return IncidentCorrelator(
        path,
        recovery_timeout=timeout,
    ).correlate(
        hostname=HOSTNAME,
        failure_type="http_availability",
        fault_injected_at=FAULT_TIME,
    )


def test_incident_inside_window(tmp_path):
    path = write_log(
        tmp_path,
        make_events([120, 121, 135]),
    )

    assert correlate(path)["success"] is True


def test_incident_before_window(tmp_path):
    path = write_log(
        tmp_path,
        make_events([-120, -119, -100]),
    )

    assert correlate(path) is None


def test_incident_after_window(tmp_path):
    path = write_log(
        tmp_path,
        make_events([500, 501, 515]),
    )

    assert correlate(path) is None


def test_recovery_after_deadline(tmp_path):
    path = write_log(
        tmp_path,
        make_events([450, 460, 481]),
    )

    assert correlate(path) is None


def test_recovery_at_exact_deadline(tmp_path):
    path = write_log(
        tmp_path,
        make_events([450, 460, 480]),
    )

    assert correlate(path)["success"] is True


def test_future_incident_does_not_create_ambiguity(tmp_path):
    events = make_events(
        [120, 121, 135],
        "valid-incident",
    ) + make_events(
        [600, 601, 615],
        "future-incident",
    )

    path = write_log(tmp_path, events)

    result = correlate(path)

    assert result["incident_id"] == "valid-incident"


def test_custom_recovery_timeout(tmp_path):
    path = write_log(
        tmp_path,
        make_events([120, 121, 135]),
    )

    assert correlate(path, timeout=100) is None


@pytest.mark.parametrize("timeout", [0, -1])
def test_invalid_recovery_timeout(tmp_path, timeout):
    with pytest.raises(ValueError):
        IncidentCorrelator(
            tmp_path / "incidents.jsonl",
            recovery_timeout=timeout,
        )