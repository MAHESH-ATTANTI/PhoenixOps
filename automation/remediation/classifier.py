
"""Failure classification for PhoenixOps."""

from dataclasses import dataclass
from enum import Enum

from .config import Config


class FailureType(str, Enum):

    HTTP_AVAILABILITY = "http_availability"
    HTTP_CONTENT_DRIFT = "http_content_drift"
    HIGH_CPU = "high_cpu"
    DISK_PRESSURE = "disk_pressure"
    HOST_UNREACHABLE = "host_unreachable"
    UNKNOWN = "unknown"
    IGNORED = "ignored"


@dataclass(frozen=True)
class Classification:

    failure_type: FailureType
    eligible: bool
    reason: str


class FailureClassifier:

    SERVICE_MAPPING = {
        "HTTP Availability":
            FailureType.HTTP_AVAILABILITY,

        "HTTP Content Integrity":
            FailureType.HTTP_CONTENT_DRIFT,

        "CPU Utilization":
            FailureType.HIGH_CPU,

        "Current Load":
            FailureType.HIGH_CPU,

        "Disk Usage":
            FailureType.DISK_PRESSURE,

        "Root Partition":
            FailureType.DISK_PRESSURE,

        "Host Reachability":
            FailureType.HOST_UNREACHABLE,

        "PING":
            FailureType.HOST_UNREACHABLE,
    }

    def __init__(self, config: Config):

        self.config = config

        self.allowed_hosts = config.get(
            "discovery", "allowed_hosts"
        )

        self.trigger_state = config.get(
            "remediation", "trigger_state"
        )

        self.trigger_state_type = config.get(
            "remediation", "trigger_state_type"
        )

    def classify(
        self,
        hostname: str,
        service: str,
        state: str,
        state_type: str,
    ) -> Classification:

        if self.config.get(
            "remediation", "enabled"
        ) is not True:

            return Classification(
                FailureType.IGNORED,
                False,
                "Remediation engine disabled",
            )

        if hostname not in self.allowed_hosts:

            return Classification(
                FailureType.IGNORED,
                False,
                "Unauthorized host",
            )

        if (
            state.upper() != self.trigger_state
            or state_type.upper()
            != self.trigger_state_type
        ):

            return Classification(
                FailureType.IGNORED,
                False,
                "Event is not HARD CRITICAL",
            )

        failure_type = self.SERVICE_MAPPING.get(
            service,
            FailureType.UNKNOWN,
        )

        if failure_type == FailureType.UNKNOWN:

            return Classification(
                failure_type,
                False,
                "Unsupported monitoring service",
            )

        return Classification(
            failure_type,
            True,
            "Confirmed failure eligible for policy evaluation",
        )
