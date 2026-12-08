import json
import math
import time
from pathlib import Path

from automation.chaos.health import HealthChecker
from automation.chaos.safety import (
    ChaosSafety,
    ChaosSafetyError,
)


class ExperimentPreflight:
    def __init__(
        self,
        state_directory="/var/lib/phoenixops",
        clock=time.time,
    ):
        self.safety = ChaosSafety()
        self.config = self.safety.config
        self.state_directory = Path(state_directory)
        self.clock = clock

        testing = self.config["testing"]

        self.health = HealthChecker(
            timeout=testing["http_timeout_seconds"],
            expected_status=testing["expected_http_status"],
            expected_content=testing["expected_content"],
        )

    def read_state(self, hostname):
        self.safety.validate_target(hostname)

        if not self.state_directory.is_dir():
            raise ChaosSafetyError(
                "Remediation state directory unavailable"
            )

        path = self.state_directory / f"{hostname}.json"

        if not path.exists():
            raise ChaosSafetyError(
                "Expected remediation state file not found"
            )

        try:
            with path.open(encoding="utf-8") as file:
                state = json.load(file)

            if not isinstance(state, dict):
                raise ValueError("Invalid state object")

            if state.get("hostname") != hostname:
                raise ValueError("Hostname mismatch")

            if state.get("status") not in (
                "pending",
                "success",
                "failed",
            ):
                raise ValueError("Invalid remediation status")

            last_attempt = float(state["last_attempt"])

            if (
                not math.isfinite(last_attempt)
                or last_attempt < 0
            ):
                raise ValueError("Invalid attempt timestamp")

            return state

        except (OSError, ValueError, KeyError, TypeError) as error:
            raise ChaosSafetyError(
                "Unable to validate remediation state"
            ) from error

    def cooldown_remaining(self, state):
        cooldown = self.config["testing"][
            "cooldown_seconds"
        ]

        elapsed = max(
            0,
            self.clock() - float(state["last_attempt"]),
        )

        return max(0, cooldown - elapsed)

    def inspect(self, hostname):
        self.safety.validate_target(hostname)

        reference = self.config["safety"][
            "reference_host"
        ]

        target_ip = self.config["hosts"][
            hostname
        ]["private_ip"]

        reference_ip = self.config["hosts"][
            reference
        ]["private_ip"]

        target_health = self.health.check(target_ip)
        reference_health = self.health.check(reference_ip)

        state = self.read_state(hostname)

        cooldown = self.cooldown_remaining(state)
        pending = state["status"] == "pending"

        ready = (
            target_health.healthy
            and reference_health.healthy
            and cooldown == 0
            and not pending
        )

        return {
            "hostname": hostname,
            "target_healthy": target_health.healthy,
            "reference_healthy": reference_health.healthy,
            "cooldown_remaining": round(cooldown, 3),
            "pending_remediation": pending,
            "ready": ready,
        }