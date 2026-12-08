
"""Safe reconciliation of pending SSM commands."""

from dataclasses import dataclass

from .aws_client import AWSClientError


@dataclass(frozen=True)
class ReconciliationResult:

    resolved: bool
    status: str
    reason: str


class PendingReconciler:

    def __init__(self, aws, state, logger):

        self.aws = aws
        self.state = state
        self.logger = logger

    def reconcile(self, hostname):

        with self.state.host_lock(
            hostname
        ) as acquired:

            if not acquired:

                return ReconciliationResult(
                    False,
                    "LOCKED",
                    "Host lock already held",
                )

            record = self.state.read_state(
                hostname
            )

            if record.get("status") != "pending":

                return ReconciliationResult(
                    False,
                    "NOT_PENDING",
                    "No pending execution",
                )

            command_id = record.get("command_id")
            instance_id = record.get("instance_id")

            if not command_id or not instance_id:

                return ReconciliationResult(
                    False,
                    "MANUAL_REVIEW",
                    "Command or instance ID unavailable",
                )

            try:

                response = self.aws.get_command_result(
                    command_id,
                    instance_id,
                )

            except AWSClientError:

                return ReconciliationResult(
                    False,
                    "UNCONFIRMED",
                    "Unable to confirm remote execution",
                )

            status = response.get(
                "Status", "Pending"
            )

            if status not in {
                "Success",
                "Failed",
                "Cancelled",
            }:

                return ReconciliationResult(
                    False,
                    "UNCONFIRMED",
                    f"Remote status: {status}",
                )

            incident_id = (
                record.get("incident_id")
                or self.logger.new_incident_id()
            )

            self.logger.log(
                incident_id=incident_id,
                hostname=hostname,
                event="PENDING_COMMAND_RECONCILED",
                message=(
                    "Remote execution confirmed; "
                    "HTTP recovery not verified"
                ),
                level="WARNING",
                details={
                    "command_id": command_id,
                    "instance_id": instance_id,
                    "remote_status": status,
                },
            )

            # Remote completion does not prove HTTP recovery.
            # Mark failed until recovery is independently verified.
            self.state.mark_finished(
                hostname,
                False,
            )

            return ReconciliationResult(
                True,
                "RECONCILED",
                "Remote execution confirmed",
            )
