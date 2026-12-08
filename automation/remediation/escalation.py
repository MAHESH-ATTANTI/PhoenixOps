
"""Failure escalation and notification for PhoenixOps."""

import json

from dataclasses import dataclass
from typing import Optional

from botocore.exceptions import BotoCoreError, ClientError

from .config import Config
from .incident_logger import IncidentLogger


@dataclass(frozen=True)
class EscalationResult:

    escalated: bool
    notification_sent: bool
    reason: str
    message_id: Optional[str] = None


class EscalationManager:

    def __init__(
        self,
        config: Config,
        logger: IncidentLogger,
        sns_client=None,
    ):

        self.config = config
        self.logger = logger
        self.sns_client = sns_client

        self.enabled = config.get(
            "escalation", "enabled"
        )

        self.sns_enabled = config.get(
            "escalation", "sns_enabled"
        )

        self.topic_arn = config.get(
            "escalation", "sns_topic_arn"
        )

        self.region = config.get(
            "aws", "region"
        )

    def _valid_topic(self):

        if not isinstance(self.topic_arn, str):
            return False

        parts = self.topic_arn.split(":", 5)

        return (
            len(parts) == 6
            and parts[0] == "arn"
            and parts[1] == "aws"
            and parts[2] == "sns"
            and parts[3] == self.region
            and len(parts[4]) == 12
            and parts[4].isdigit()
            and bool(parts[5])
        )

    def escalate(
        self,
        incident_id: str,
        hostname: str,
        service: str,
        failure_type: str,
        reason: str,
        attempts: int = 0,
        command_id: Optional[str] = None,
    ) -> EscalationResult:

        details = {
            "attempts": attempts,
            "command_id": command_id,
        }

        def write_event(event, message, level):

            self.logger.log(
                incident_id=incident_id,
                hostname=hostname,
                service=service,
                failure_type=failure_type,
                event=event,
                message=message,
                level=level,
                details=details,
            )

        if self.enabled is not True:

            write_event(
                "ESCALATION_DISABLED",
                "Escalation is disabled",
                "WARNING",
            )

            return EscalationResult(
                False,
                False,
                "Escalation disabled",
            )

        write_event(
            "ESCALATION_REQUIRED",
            reason,
            "ERROR",
        )

        if self.sns_enabled is not True:

            write_event(
                "NOTIFICATION_SKIPPED",
                "SNS notification is disabled",
                "INFO",
            )

            return EscalationResult(
                True,
                False,
                "Escalation recorded locally",
            )

        if (
            not self._valid_topic()
            or self.sns_client is None
        ):

            write_event(
                "NOTIFICATION_FAILED",
                "SNS configuration is incomplete",
                "ERROR",
            )

            return EscalationResult(
                True,
                False,
                "Invalid SNS configuration",
            )

        payload = {
            "project": self.config.get("project"),
            "environment": self.config.get(
                "environment"
            ),
            "incident_id": incident_id,
            "hostname": hostname,
            "service": service,
            "failure_type": failure_type,
            "reason": reason,
            "attempts": attempts,
            "command_id": command_id,
        }

        try:

            response = self.sns_client.publish(
                TopicArn=self.topic_arn,
                Subject="PhoenixOps - Incident Escalation",
                Message=json.dumps(
                    payload,
                    indent=2,
                ),
            )

        except (ClientError, BotoCoreError):

            write_event(
                "NOTIFICATION_UNCONFIRMED",
                "SNS publish failed or is unconfirmed",
                "ERROR",
            )

            return EscalationResult(
                True,
                False,
                "SNS publication unconfirmed",
            )

        message_id = response.get("MessageId")

        if not message_id:

            write_event(
                "NOTIFICATION_UNCONFIRMED",
                "SNS message ID not returned",
                "ERROR",
            )

            return EscalationResult(
                True,
                False,
                "SNS publication unconfirmed",
            )

        details["message_id"] = message_id

        write_event(
            "NOTIFICATION_PUBLISHED",
            "SNS accepted the notification",
            "INFO",
        )

        return EscalationResult(
            True,
            True,
            "SNS notification published",
            message_id,
        )
