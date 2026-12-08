import json
from datetime import datetime, timedelta
from pathlib import Path


class IncidentCorrelationError(Exception):
    pass


class IncidentCorrelator:
    def __init__(self, log_path, recovery_timeout=480):
        self.log_path = Path(log_path)

        if recovery_timeout <= 0:
            raise ValueError("Recovery timeout must be positive")

        self.recovery_timeout = recovery_timeout

    @staticmethod
    def parse_timestamp(value):
        timestamp = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

        if timestamp.tzinfo is None:
            raise ValueError("Timezone is required")

        return timestamp

    def read_events(self):
        if not self.log_path.is_file():
            raise IncidentCorrelationError(
                "Incident log not found"
            )

        events = []

        with self.log_path.open(encoding="utf-8") as file:
            for line in file:
                if not line.endswith("\n"):
                    continue

                try:
                    event = json.loads(line)

                    if not isinstance(event, dict):
                        continue

                    self.parse_timestamp(event["timestamp"])
                    events.append(event)

                except (
                    ValueError,
                    KeyError,
                    TypeError,
                    AttributeError,
                ):
                    continue

        return events

    def correlate(
        self,
        hostname,
        failure_type,
        fault_injected_at,
    ):
        start = self.parse_timestamp(fault_injected_at)

        end = start + timedelta(
            seconds=self.recovery_timeout
        )

        allowed_types = {failure_type}

        if failure_type == "http_availability":
            allowed_types.add("http_content_drift")

        matching = [
            event
            for event in self.read_events()
            if event.get("hostname") == hostname
            and event.get("failure_type") in allowed_types
            and start
            <= self.parse_timestamp(event["timestamp"])
            <= end
        ]

        matching.sort(
            key=lambda event: self.parse_timestamp(
                event["timestamp"]
            )
        )

        incidents = {}

        for event in matching:
            incident_id = event.get("incident_id")

            if incident_id:
                incidents.setdefault(
                    incident_id, []
                ).append(event)

        candidates = []

        for incident_id, events in incidents.items():
            event_names = {
                event.get("event")
                for event in events
            }

            required = {
                "FAILURE_DETECTED",
                "COMMAND_DISPATCHED",
                "RECOVERY_VERIFIED",
            }

            if required.issubset(event_names):
                candidates.append((incident_id, events))

        if not candidates:
            return None

        if len(candidates) != 1:
            raise IncidentCorrelationError(
                "Multiple recovery incidents matched"
            )

        incident_id, events = candidates[0]

        def first_event(name):
            return next(
                event
                for event in events
                if event.get("event") == name
            )

        hard = first_event("FAILURE_DETECTED")
        dispatch = first_event("COMMAND_DISPATCHED")
        recovery = first_event("RECOVERY_VERIFIED")

        timestamps = [
            self.parse_timestamp(event["timestamp"])
            for event in (hard, dispatch, recovery)
        ]

        if timestamps != sorted(timestamps):
            raise IncidentCorrelationError(
                "Invalid incident event sequence"
            )

        return {
            "incident_id": incident_id,
            "actual_failure_type": hard["failure_type"],
            "hard_failure_at": hard["timestamp"],
            "command_dispatched_at": dispatch["timestamp"],
            "recovery_verified_at": recovery["timestamp"],
            "attempts": sum(
                event.get("event") == "COMMAND_DISPATCHED"
                for event in events
            ),
            "success": True,
        }