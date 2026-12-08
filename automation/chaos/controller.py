import json
import os
import time

from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from automation.chaos.preflight import ExperimentPreflight
from automation.chaos.locking import ExperimentLock
from automation.chaos.correlation import IncidentCorrelator
from automation.chaos.metrics import RecoveryMetrics
from automation.chaos.safety import ChaosSafetyError
from automation.chaos.scenarios import get_scenario
from automation.chaos.nagios_parser import NagiosLogParser


class ExperimentController:
    def __init__(
        self,
        state_directory="/var/lib/phoenixops",
        results_directory="/var/lib/phoenixops/chaos/results",
        lock_directory="/var/lib/phoenixops/chaos/locks",
        clock=time.monotonic,
        sleep=time.sleep,
    ):
        self.preflight = ExperimentPreflight(
            state_directory=state_directory
        )

        self.config = self.preflight.config

        self.results_directory = Path(results_directory)

        self.lock = ExperimentLock(lock_directory)

        testing = self.config["testing"]

        self.recovery_timeout = testing[
            "recovery_timeout_seconds"
        ]

        self.poll_interval = testing[
            "poll_interval_seconds"
        ]

        self.correlator = IncidentCorrelator(
            self.config["paths"]["incident_log"],
            recovery_timeout=self.recovery_timeout,
        )

        self.nagios_parser = NagiosLogParser()

        self.clock = clock
        self.sleep = sleep

    def save_result(self, experiment_id, result):
        self.results_directory.mkdir(
            parents=True,
            exist_ok=True,
        )

        path = self.results_directory / (
            f"{experiment_id}.json"
        )

        fd = os.open(
            path,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL,
            0o640,
        )

        with os.fdopen(fd, "w", encoding="utf-8") as file:
            json.dump(result, file, indent=4)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())

        return path

    def collect_detection(
        self,
        hostname,
        failure_type,
        fault_injected_at,
    ):
        try:
            return self.nagios_parser.find_first_detection(
                hostname=hostname,
                failure_type=failure_type,
                fault_injected_at=fault_injected_at,
                recovery_timeout=self.recovery_timeout,
            )

        except OSError:
            return None

    def wait_for_recovery(
        self,
        hostname,
        scenario,
        fault_injected_at,
    ):
        fault = get_scenario(scenario)

        fault_time = IncidentCorrelator.parse_timestamp(
            fault_injected_at
        )

        elapsed = max(
            0,
            (datetime.now(timezone.utc) - fault_time).total_seconds(),
        )

        deadline = self.clock() + max(
            0,
            self.recovery_timeout - elapsed,
        )

        target_ip = self.config["hosts"][
            hostname
        ]["private_ip"]

        reference_host = self.config["safety"][
            "reference_host"
        ]

        reference_ip = self.config["hosts"][
            reference_host
        ]["private_ip"]

        metrics = RecoveryMetrics(
            scenario=scenario,
            hostname=hostname,
            fault_injected_at=fault_injected_at,
        )

        while self.clock() < deadline:

            reference = self.preflight.health.check(
                reference_ip
            )

            if not reference.healthy:
                raise ChaosSafetyError(
                    "Reference server became unhealthy"
                )

            incident = self.correlator.correlate(
                hostname=hostname,
                failure_type=fault.expected_failure,
                fault_injected_at=fault_injected_at,
            )

            if incident:
                target = self.preflight.health.check(
                    target_ip
                )

                if target.healthy:
                    metrics.incident_id = incident[
                        "incident_id"
                    ]

                    metrics.hard_failure_at = incident[
                        "hard_failure_at"
                    ]

                    metrics.command_dispatched_at = incident[
                        "command_dispatched_at"
                    ]

                    metrics.recovery_verified_at = incident[
                        "recovery_verified_at"
                    ]

                    metrics.attempts = incident["attempts"]
                    metrics.success = True

                    detection = self.collect_detection(
                        hostname,
                        fault.expected_failure,
                        fault_injected_at,
                    )

                    if detection:
                        detected_at = (
                            IncidentCorrelator.parse_timestamp(
                                detection
                            )
                        )

                        hard_at = (
                            IncidentCorrelator.parse_timestamp(
                                metrics.hard_failure_at
                            )
                        )

                        if detected_at <= hard_at:
                            metrics.failure_detected_at = (
                                detection
                            )

                    result = metrics.to_dict()

                    result["actual_failure_type"] = (
                        incident.get(
                            "actual_failure_type",
                            fault.expected_failure,
                        )
                    )

                    result["detection_timestamp_available"] = (
                        metrics.failure_detected_at is not None
                    )

                    result["reference_healthy_at_verification"] = (
                        True
                    )

                    return result

            remaining = deadline - self.clock()

            if remaining > 0:
                self.sleep(
                    min(self.poll_interval, remaining)
                )

        return metrics.to_dict()

    def run(
        self,
        hostname,
        scenario,
        confirmed,
        inject_fault,
    ):
        self.preflight.safety.validate_target(hostname)
        self.preflight.safety.validate_scenario(scenario)
        self.preflight.safety.validate_confirmation(confirmed)

        if scenario not in (
            "nginx_stop",
            "nginx_package_removal",
            "website_file_deletion",
            "website_content_drift",
        ):
            raise ChaosSafetyError(
                "Scenario not yet approved for live execution"
            )

        experiment_id = str(uuid4())

        with self.lock.acquire():

            preflight = self.preflight.inspect(hostname)

            if preflight["ready"]:
                started_at = datetime.now(timezone.utc)

                fault_injected_at = inject_fault()

                fault_time = IncidentCorrelator.parse_timestamp(
                    fault_injected_at
                )

                now = datetime.now(timezone.utc)

                if not started_at <= fault_time <= now:
                    raise ChaosSafetyError(
                        "Invalid fault injection timestamp"
                    )

                result = self.wait_for_recovery(
                    hostname,
                    scenario,
                    fault_injected_at,
                )

                result.update({
                    "experiment_id": experiment_id,
                    "execution_mode": "operator_assisted",
                    "report_generation": "automatic",
                    "completed_at": (
                        datetime.now(timezone.utc).isoformat()
                    ),
                })

                path = self.save_result(
                    experiment_id,
                    result,
                )

                print(f"Experiment report: {path}")

                if not result["success"]:
                    raise ChaosSafetyError(
                        "Recovery timeout. Manual recovery "
                        "and reconciliation required."
                    )

                return result

        raise ChaosSafetyError(
            "Experiment preflight failed"
        )
