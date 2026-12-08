import json
from pathlib import Path


class ChaosSafetyError(Exception):
    pass


class ChaosSafety:
    def __init__(self, config_path=None):
        default_path = (
            Path(__file__).resolve().parent
            / "config"
            / "chaos.json"
        )

        self.config_path = Path(config_path or default_path)

        with self.config_path.open(encoding="utf-8") as file:
            self.config = json.load(file)

        self.safety = self.config["safety"]

    def validate_target(self, hostname):
        if hostname not in self.safety["allowed_hosts"]:
            raise ChaosSafetyError("Target is not allowlisted")

        if hostname == self.safety["reference_host"]:
            raise ChaosSafetyError(
                "Reference server must remain healthy"
            )

        if hostname != self.safety["primary_target"]:
            raise ChaosSafetyError("Invalid primary target")

        return True

    def validate_scenario(self, scenario):
        if scenario not in self.config["scenarios"]:
            raise ChaosSafetyError("Unsupported fault scenario")

        return True

    def validate_confirmation(self, confirmed):
        if self.safety["require_confirmation"]:
            if confirmed is not True:
                raise ChaosSafetyError(
                    "Explicit confirmation is required"
                )

        return True

    def validate_health(self, target_healthy, reference_healthy):
        if not target_healthy:
            raise ChaosSafetyError(
                "Target server is already unhealthy"
            )

        if not reference_healthy:
            raise ChaosSafetyError(
                "Reference server is unhealthy"
            )

        return True

    def validate_execution(
        self,
        hostname,
        scenario,
        confirmed,
        target_healthy,
        reference_healthy,
        active_faults=0,
        cooldown_remaining=0,
        pending_remediation=False,
    ):
        self.validate_target(hostname)
        self.validate_scenario(scenario)
        self.validate_confirmation(confirmed)
        self.validate_health(
            target_healthy,
            reference_healthy,
        )

        if active_faults < 0:
            raise ChaosSafetyError("Invalid active fault count")

        if active_faults >= self.safety[
            "maximum_concurrent_faults"
        ]:
            raise ChaosSafetyError(
                "Concurrent fault limit reached"
            )

        if cooldown_remaining > 0:
            raise ChaosSafetyError(
                "Remediation cooldown is still active"
            )

        if pending_remediation:
            raise ChaosSafetyError(
                "A remediation command is still pending"
            )

        return True