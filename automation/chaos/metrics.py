from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Optional


@dataclass
class RecoveryMetrics:
    scenario: str
    hostname: str
    fault_injected_at: str

    failure_detected_at: Optional[str] = None
    hard_failure_at: Optional[str] = None
    command_dispatched_at: Optional[str] = None
    recovery_verified_at: Optional[str] = None

    success: bool = False
    attempts: int = 0
    incident_id: Optional[str] = None
    recovery_mode: str = "event_driven"

    @staticmethod
    def duration(start, end):
        if not start or not end:
            return None

        start_time = datetime.fromisoformat(
            start.replace("Z", "+00:00")
        )

        end_time = datetime.fromisoformat(
            end.replace("Z", "+00:00")
        )

        seconds = (end_time - start_time).total_seconds()

        if seconds < 0:
            raise ValueError("Invalid timestamp sequence")

        return round(seconds, 3)

    def calculate(self):
        return {
            "detection_time_seconds": self.duration(
                self.fault_injected_at,
                self.failure_detected_at,
            ),
            "recovery_time_seconds": self.duration(
                self.fault_injected_at,
                self.recovery_verified_at,
            ),
            "confirmation_time_seconds": self.duration(
                self.failure_detected_at,
                self.hard_failure_at,
            ),
            "dispatch_delay_seconds": self.duration(
                self.hard_failure_at,
                self.command_dispatched_at,
            ),
            "remediation_duration_seconds": self.duration(
                self.command_dispatched_at,
                self.recovery_verified_at,
            ),
        }

    def to_dict(self):
        result = asdict(self)
        result.update(self.calculate())
        return result