import json

from pathlib import Path
from datetime import datetime


from dashboard.config import INCIDENT_LOG

MAX_READ_BYTES = 5 * 1024 * 1024
MAX_INCIDENTS = 50

PUBLIC_FIELDS = (
    "timestamp",
    "incident_id",
    "hostname",
    "service",
    "failure_type",
    "event",
    "level",
)


def timestamp_value(value):
    try:
        return datetime.fromisoformat(
            value.replace("Z", "+00:00")
        ).timestamp()

    except (ValueError, TypeError, AttributeError):
        return 0


def read_events(path):
    events = []
    invalid_records = 0

    try:
        with Path(path).open("rb") as file:
            file.seek(0, 2)

            size = file.tell()
            start = max(0, size - MAX_READ_BYTES)

            file.seek(start)

            if start:
                file.readline()

            content = file.read(MAX_READ_BYTES)

        lines = content.splitlines()

        # Ignore a record that is still being written.
        if content and not content.endswith(b"\n"):
            lines = lines[:-1]

        for line in lines:
            try:
                record = json.loads(line)

                if not isinstance(record, dict):
                    invalid_records += 1
                    continue

                if not all(
                    isinstance(record.get(key), str)
                    for key in (
                        "incident_id",
                        "timestamp",
                        "event",
                        "hostname",
                    )
                ):
                    invalid_records += 1
                    continue

                if record.get("project") != "PhoenixOps":
                    continue

                if record.get("environment") != "dev":
                    continue

                events.append({
                    key: record.get(key)
                    for key in PUBLIC_FIELDS
                })

            except (ValueError, UnicodeError):
                invalid_records += 1

        return {
            "available": True,
            "events": events,
            "invalid_records": invalid_records,
            "truncated": start > 0,
        }

    except OSError:
        return {
            "available": False,
            "events": [],
            "invalid_records": 0,
            "truncated": False,
        }


def incident_status(events):
    names = {
        event["event"]
        for event in events
    }

    if "RECOVERY_VERIFIED" in names:
        return "recovered"

    if "ESCALATION_REQUIRED" in names:
        return "escalated"

    if "VERIFICATION_FAILED" in names:
        return "verification_failed"

    if "PENDING_COMMAND_RECONCILED" in names:
        return "reconciled"

    if any(
        name.startswith("REMEDIATION_SKIPPED")
        or name.startswith("SKIPPED")
        or name == "EVENT_IGNORED"
        for name in names
    ):
        return "skipped"

    if "ENGINE_ERROR" in names:
        return "error"

    if "COMMAND_DISPATCHED" in names:
        return "dispatched_unverified"

    return "unresolved"


def group_incidents(events):
    grouped = {}

    for event in events:
        grouped.setdefault(
            event["incident_id"], []
        ).append(event)

    incidents = []

    for incident_id, timeline in grouped.items():
        timeline.sort(
            key=lambda event: timestamp_value(
                event["timestamp"]
            )
        )

        first = timeline[0]
        latest = timeline[-1]

        incidents.append({
            "incident_id": incident_id,
            "hostname": first["hostname"],
            "service": first["service"],
            "failure_type": first["failure_type"],
            "started_at": first["timestamp"],
            "updated_at": latest["timestamp"],
            "latest_event": latest["event"],
            "status": incident_status(timeline),
            "event_count": len(timeline),
            "timeline": timeline,
        })

    return sorted(
        incidents,
        key=lambda item: timestamp_value(
            item["updated_at"]
        ),
        reverse=True,
    )


def get_incident_history(path=None):
    data = read_events(path or INCIDENT_LOG)

    incidents = group_incidents(
        data["events"]
    )

    return {
        "available": data["available"],
        "invalid_records": data["invalid_records"],
        "truncated": data["truncated"],
        "total_incidents": len(incidents),
        "incidents": incidents[:MAX_INCIDENTS],
    }