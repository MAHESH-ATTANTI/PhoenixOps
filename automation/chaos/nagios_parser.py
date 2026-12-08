import re
from datetime import datetime, timezone, timedelta
from pathlib import Path


class NagiosLogParser:
    ALERT_PATTERN = re.compile(
        r"^\[(\d+)\]\s+SERVICE ALERT:\s+"
        r"([^;]+);([^;]+);([^;]+);"
        r"([^;]+);(\d+);(.*)$"
    )

    def __init__(
        self,
        log_path="/var/log/nagios4/nagios.log",
    ):
        self.log_path = Path(log_path)

    @staticmethod
    def parse_timestamp(value):
        timestamp = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

        if timestamp.tzinfo is None:
            raise ValueError("Timezone is required")

        return timestamp

    def read_alerts(self):
        alerts = []

        with self.log_path.open(encoding="utf-8") as file:
            for line in file:
                if not line.endswith("\n"):
                    continue

                match = self.ALERT_PATTERN.match(line)

                if not match:
                    continue

                (
                    epoch,
                    hostname,
                    service,
                    state,
                    state_type,
                    attempt,
                    output,
                ) = match.groups()

                timestamp = datetime.fromtimestamp(
                    int(epoch),
                    tz=timezone.utc,
                )

                alerts.append({
                    "timestamp": timestamp,
                    "hostname": hostname,
                    "service": service,
                    "state": state,
                    "state_type": state_type,
                    "attempt": int(attempt),
                    "output": output,
                })

        return sorted(
            alerts,
            key=lambda alert: alert["timestamp"],
        )

    def find_first_detection(
        self,
        hostname,
        failure_type,
        fault_injected_at,
        recovery_timeout=480,
    ):
        if recovery_timeout <= 0:
            raise ValueError(
                "Recovery timeout must be positive"
            )

        start = self.parse_timestamp(fault_injected_at)

        end = start + timedelta(
            seconds=recovery_timeout
        )

        services = {
            "http_availability": {
                "HTTP Availability",
                "HTTP Content Integrity",
            },
            "http_content_drift": {
                "HTTP Content Integrity",
            },
        }

        allowed_services = services.get(failure_type)

        if allowed_services is None:
            raise ValueError(
                "Unsupported failure type"
            )

        for alert in self.read_alerts():
            if (
                alert["hostname"] == hostname
                and alert["service"] in allowed_services
                and alert["state"] == "CRITICAL"
                and alert["state_type"] in {"SOFT", "HARD"}
                and start <= alert["timestamp"] <= end
            ):
                return (
                    alert["timestamp"]
                    .isoformat()
                    .replace("+00:00", "Z")
                )

        return None