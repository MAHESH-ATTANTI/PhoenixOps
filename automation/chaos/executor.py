from dataclasses import dataclass
from datetime import datetime, timezone

from automation.chaos.safety import ChaosSafety
from automation.chaos.scenarios import get_scenario


class FaultExecutionError(Exception):
    pass


@dataclass(frozen=True)
class FaultExecutionResult:
    hostname: str
    scenario: str
    command_id: str
    submitted_at: str


class FaultExecutor:
    def __init__(self, ssm_client, ec2_client):
        self.ssm = ssm_client
        self.ec2 = ec2_client
        self.safety = ChaosSafety()

    def resolve_target(self, hostname):
        self.safety.validate_target(hostname)

        response = self.ec2.describe_instances(
            Filters=[
                {
                    "Name": "tag:Name",
                    "Values": [
                        "phoenixops-dev-web-1"
                    ],
                },
                {
                    "Name": "tag:Project",
                    "Values": ["PhoenixOps"],
                },
                {
                    "Name": "tag:Environment",
                    "Values": ["dev"],
                },
                {
                    "Name": "tag:Role",
                    "Values": ["web"],
                },
                {
                    "Name": "instance-state-name",
                    "Values": ["running"],
                },
            ]
        )

        instances = [
            instance
            for reservation in response["Reservations"]
            for instance in reservation["Instances"]
        ]

        if len(instances) != 1:
            raise FaultExecutionError(
                "Expected exactly one running target"
            )

        instance = instances[0]

        expected_ip = self.safety.config[
            "hosts"
        ][hostname]["private_ip"]

        if instance.get("PrivateIpAddress") != expected_ip:
            raise FaultExecutionError(
                "Target private IP mismatch"
            )

        return instance["InstanceId"]

    def inject(
        self,
        hostname,
        scenario,
        confirmed,
        target_healthy,
        reference_healthy,
        active_faults,
        cooldown_remaining,
        pending_remediation,
    ):
        self.safety.validate_execution(
            hostname=hostname,
            scenario=scenario,
            confirmed=confirmed,
            target_healthy=target_healthy,
            reference_healthy=reference_healthy,
            active_faults=active_faults,
            cooldown_remaining=cooldown_remaining,
            pending_remediation=pending_remediation,
        )

        if scenario != "nginx_stop":
            raise FaultExecutionError(
                "Scenario not yet approved for live execution"
            )

        instance_id = self.resolve_target(hostname)
        fault = get_scenario(scenario)

        commands = [
            "set -eu",
            'test "$(hostname -s)" = "phoenixops-web-1"',
            "systemctl is-active --quiet nginx",
            *fault.commands,
            "! systemctl is-active --quiet nginx",
            'printf "FAULT_INJECTED_AT="',
            "date -u +%Y-%m-%dT%H:%M:%S.%NZ",
        ]

        submitted_at = datetime.now(
            timezone.utc
        ).isoformat()

        try:
            response = self.ssm.send_command(
                InstanceIds=[instance_id],
                DocumentName="AWS-RunShellScript",
                Parameters={
                    "commands": commands,
                    "executionTimeout": ["60"],
                },
                TimeoutSeconds=60,
                Comment="PhoenixOps controlled chaos test",
            )

            command_id = response["Command"]["CommandId"]

        except Exception as error:
            raise FaultExecutionError(
                "Dispatch outcome unconfirmed. "
                "Inspect SSM before attempting another fault."
            ) from error

        return FaultExecutionResult(
            hostname=hostname,
            scenario=scenario,
            command_id=command_id,
            submitted_at=submitted_at,
        )