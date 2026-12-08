
"""Remediation policy engine for PhoenixOps."""

from dataclasses import dataclass
from enum import Enum

from .config import Config

from .classifier import (
    Classification,
    FailureType,
)


class PolicyAction(str, Enum):

    REMEDIATE = "remediate"
    ESCALATE = "escalate"
    IGNORE = "ignore"


@dataclass(frozen=True)
class PolicyDecision:

    action: PolicyAction
    failure_type: FailureType
    reason: str
    max_attempts: int = 0
    cooldown_seconds: int = 0


class PolicyEngine:

    REMEDIATION_FAILURES = frozenset({
        FailureType.HTTP_AVAILABILITY,
        FailureType.HTTP_CONTENT_DRIFT,
    })

    ESCALATION_FAILURES = frozenset({
        FailureType.HIGH_CPU,
        FailureType.DISK_PRESSURE,
        FailureType.HOST_UNREACHABLE,
    })

    def __init__(self, config: Config):

        self.config = config

    def evaluate(
        self,
        classification: Classification,
    ) -> PolicyDecision:

        failure_type = classification.failure_type

        # Reject events that failed classification.
        if not classification.eligible:

            return PolicyDecision(
                action=PolicyAction.IGNORE,
                failure_type=failure_type,
                reason=classification.reason,
            )

        # Authorize Puppet remediation.
        if failure_type in self.REMEDIATION_FAILURES:

            return PolicyDecision(
                action=PolicyAction.REMEDIATE,
                failure_type=failure_type,
                reason="Approved Puppet remediation policy",
                max_attempts=self.config.get(
                    "remediation", "max_attempts"
                ),
                cooldown_seconds=self.config.get(
                    "remediation", "cooldown_seconds"
                ),
            )

        # Escalate failures without an approved repair.
        if failure_type in self.ESCALATION_FAILURES:

            return PolicyDecision(
                action=PolicyAction.ESCALATE,
                failure_type=failure_type,
                reason=(
                    "Failure requires investigation; "
                    "automatic remediation not authorized"
                ),
            )

        # Default-deny policy.
        return PolicyDecision(
            action=PolicyAction.IGNORE,
            failure_type=failure_type,
            reason="No approved policy for this failure",
        )
