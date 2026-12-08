
"""Central remediation orchestration for PhoenixOps."""

import time

from dataclasses import dataclass

from .aws_client import AWSClientError
from .classifier import FailureClassifier
from .policies import PolicyEngine, PolicyAction
from .discovery import DiscoveryError
from .retry import RetryManager, AttemptResult
from .state import StateError


@dataclass(frozen=True)
class EngineResult:

    success: bool
    status: str
    incident_id: str
    reason: str
    attempts: int = 0


class RemediationEngine:

    EXECUTION_BUDGET = 240
    VERIFICATION_RESERVE = 30
    MINIMUM_ATTEMPT_BUDGET = 60
    DISPATCH_RESERVE = 15

    def __init__(
        self,
        config,
        aws_client,
        discovery,
        state,
        logger,
        verifier,
        escalation,
    ):

        self.config = config
        self.aws = aws_client
        self.discovery = discovery
        self.state = state
        self.logger = logger
        self.verifier = verifier
        self.escalation = escalation

        self.classifier = FailureClassifier(config)
        self.policy = PolicyEngine(config)
        self.retry = RetryManager(config)

    def process(
        self,
        hostname,
        service,
        state,
        state_type,
    ) -> EngineResult:

        started = time.monotonic()

        incident_id = self.logger.new_incident_id()

        classification = self.classifier.classify(
            hostname,
            service,
            state,
            state_type,
        )

        decision = self.policy.evaluate(
            classification
        )

        failure_type = (
            classification.failure_type.value
        )

        command_id = None
        attempts = 0

        def remaining_budget():

            return max(
                0,
                self.EXECUTION_BUDGET
                - (time.monotonic() - started),
            )

        def log(
            event,
            message,
            level="INFO",
            details=None,
        ):

            return self.logger.log(
                incident_id=incident_id,
                hostname=hostname,
                service=service,
                failure_type=failure_type,
                event=event,
                message=message,
                level=level,
                details=details,
            )

        def result(success, status, reason):

            return EngineResult(
                success,
                status,
                incident_id,
                reason,
                attempts,
            )

        def escalate(reason):

            outcome = self.escalation.escalate(
                incident_id=incident_id,
                hostname=hostname,
                service=service,
                failure_type=failure_type,
                reason=reason,
                attempts=attempts,
                command_id=command_id,
            )

            return result(
                False,
                (
                    "ESCALATED"
                    if outcome.escalated
                    else "FAILED"
                ),
                reason,
            )

        if decision.action == PolicyAction.IGNORE:

            log(
                "EVENT_IGNORED",
                decision.reason,
            )

            return result(
                True,
                "IGNORED",
                decision.reason,
            )

        log(
            "FAILURE_DETECTED",
            "Confirmed monitoring failure received",
            details={
                "state": state,
                "state_type": state_type,
            },
        )

        log(
            "FAILURE_CLASSIFIED",
            classification.reason,
        )

        log(
            "POLICY_SELECTED",
            decision.reason,
            details={
                "action": decision.action.value,
            },
        )

        if decision.action == PolicyAction.ESCALATE:

            return escalate(decision.reason)

        try:

            with self.state.host_lock(
                hostname
            ) as acquired:

                if not acquired:

                    log(
                        "REMEDIATION_SKIPPED",
                        "Host lock already held",
                    )

                    return result(
                        True,
                        "SKIPPED",
                        "Host lock already held",
                    )

                allowed, reason = (
                    self.state.can_remediate(
                        hostname
                    )
                )

                if not allowed:

                    log(
                        "REMEDIATION_SKIPPED",
                        reason,
                        "WARNING",
                    )

                    return result(
                        True,
                        "SKIPPED",
                        reason,
                    )

                target = self.discovery.resolve_host(
                    hostname
                )

                instance_id = target["instance_id"]
                address = target["private_ip"]

                log(
                    "TARGET_RESOLVED",
                    "Authorized EC2 target resolved",
                    details={
                        "instance_id": instance_id,
                        "private_ip": address,
                    },
                )

                budget = remaining_budget()

                if budget < self.MINIMUM_ATTEMPT_BUDGET:

                    return escalate(
                        "Insufficient execution budget"
                    )

                self.state.mark_started(hostname)

                persisted = self.state.read_state(
                    hostname
                )

                persisted["instance_id"] = instance_id
                persisted["incident_id"] = incident_id

                self.state.write_state(
                    hostname,
                    persisted,
                )

                remote_confirmed = False

                def operation(attempt, remaining):

                    nonlocal command_id
                    nonlocal attempts
                    nonlocal remote_confirmed

                    available = min(
                        remaining,
                        remaining_budget(),
                    )

                    if available < self.MINIMUM_ATTEMPT_BUDGET:

                        return AttemptResult(
                            False,
                            False,
                            "Insufficient attempt budget",
                        )

                    attempts = attempt
                    command_id = None
                    remote_confirmed = False

                    self.state.mark_dispatched(
                        hostname,
                        None,
                    )

                    log(
                        "REMEDIATION_ATTEMPT",
                        "Starting remediation attempt",
                        details={
                            "attempt": attempt,
                        },
                    )

                    try:

                        command_id = (
                            self.aws.send_remediation_command(
                                instance_id
                            )
                        )

                        self.state.mark_dispatched(
                            hostname,
                            command_id,
                        )

                        log(
                            "COMMAND_DISPATCHED",
                            "SSM accepted remediation command",
                            details={
                                "command_id": command_id,
                                "attempt": attempt,
                            },
                        )

                        polling_budget = max(
                            0,
                            remaining_budget()
                            - self.VERIFICATION_RESERVE,
                        )

                        execution = (
                            self.aws.wait_for_command(
                                command_id,
                                instance_id,
                                budget_seconds=polling_budget,
                            )
                        )

                    except AWSClientError:

                        return AttemptResult(
                            False,
                            False,
                            "SSM execution unconfirmed",
                        )

                    execution_status = execution[
                        "status"
                    ]

                    remote_confirmed = (
                        execution_status in {
                            "Success",
                            "Failed",
                            "Cancelled",
                        }
                    )

                    log(
                        "EXECUTION_COMPLETED",
                        "SSM execution result received",
                        details={
                            "command_id": command_id,
                            "status": execution_status,
                            "response_code": execution.get(
                                "response_code"
                            ),
                            "duration_seconds": execution.get(
                                "duration_seconds"
                            ),
                        },
                    )

                    if not remote_confirmed:

                        return AttemptResult(
                            False,
                            False,
                            "Remote execution remains unconfirmed",
                        )

                    if not execution["success"]:

                        return AttemptResult(
                            False,
                            execution_status == "Failed",
                            "SSM remediation failed",
                        )

                    verification_budget = min(
                        self.VERIFICATION_RESERVE,
                        remaining_budget(),
                    )

                    if verification_budget <= 0:

                        return AttemptResult(
                            False,
                            False,
                            "Verification budget exhausted",
                        )

                    verification = self.verifier.verify(
                        address,
                        budget_seconds=verification_budget,
                    )

                    if verification.success:

                        log(
                            "RECOVERY_VERIFIED",
                            "HTTP recovery verified",
                            details={
                                "command_id": command_id,
                                "attempt": attempt,
                                "http_status": (
                                    verification.http_status
                                ),
                                "verification_attempts": (
                                    verification.attempts
                                ),
                                "duration_seconds": round(
                                    time.monotonic() - started,
                                    2,
                                ),
                            },
                        )

                        return AttemptResult(
                            True,
                            False,
                            "Recovery verified",
                        )

                    log(
                        "VERIFICATION_FAILED",
                        verification.reason,
                        "ERROR",
                    )

                    return AttemptResult(
                        False,
                        False,
                        verification.reason,
                    )

                outcome = self.retry.execute(
                    operation,
                    budget_seconds=budget,
                    max_attempts=decision.max_attempts,
                    minimum_attempt_seconds=(
                        self.MINIMUM_ATTEMPT_BUDGET
                    ),
                )

                if remote_confirmed or attempts == 0:

                    self.state.mark_finished(
                        hostname,
                        outcome.success,
                    )

                if outcome.success:

                    return result(
                        True,
                        "RECOVERED",
                        outcome.reason,
                    )

                return escalate(outcome.reason)

        except (DiscoveryError, StateError) as exc:

            log(
                "ENGINE_ERROR",
                type(exc).__name__,
                "ERROR",
            )

            return escalate(
                "Discovery or state management failed"
            )
