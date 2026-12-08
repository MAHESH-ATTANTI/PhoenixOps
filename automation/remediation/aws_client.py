
"""AWS API integration for PhoenixOps."""

import time

import boto3

from botocore.config import Config as BotoConfig
from botocore.exceptions import BotoCoreError, ClientError

from .config import Config


class AWSClientError(Exception):
    """Raised when an AWS operation fails."""


class AWSClient:

    TERMINAL_STATUSES = {
        "Success",
        "Failed",
        "Cancelled",
        "TimedOut",
    }

    def __init__(
        self,
        config: Config,
        profile_name=None,
        session=None,
    ):

        self.region = config.get("aws", "region")

        self.document = config.get(
            "aws", "ssm_document"
        )

        self.command_timeout = config.get(
            "aws", "command_timeout"
        )

        self.execution_timeout = config.get(
            "aws", "execution_timeout"
        )

        self.poll_interval = config.get(
            "aws", "poll_interval"
        )

        self.session = (
            session if session is not None
            else boto3.Session(
                profile_name=profile_name,
                region_name=self.region,
            )
        )

        read_config = BotoConfig(
            connect_timeout=3,
            read_timeout=5,
            retries={
                "mode": "standard",
                "total_max_attempts": 1,
            },
        )

        self.ec2 = self.session.client(
            "ec2",
            region_name=self.region,
            config=read_config,
        )

        self.ssm = self.session.client(
            "ssm",
            region_name=self.region,
            config=read_config,
        )

        self.ssm_dispatch = self.session.client(
            "ssm",
            region_name=self.region,
            config=read_config,
        )

    def send_remediation_command(
        self,
        instance_id,
    ):

        try:

            response = self.ssm_dispatch.send_command(
                InstanceIds=[instance_id],
                DocumentName=self.document,
                TimeoutSeconds=self.command_timeout,
                Comment="PhoenixOps Python remediation",
            )

            return response["Command"]["CommandId"]

        except (
            ClientError,
            BotoCoreError,
            KeyError,
        ) as exc:

            raise AWSClientError(
                "SSM dispatch failed or is unconfirmed"
            ) from exc

    def get_command_result(
        self,
        command_id,
        instance_id,
    ):

        try:

            return self.ssm.get_command_invocation(
                CommandId=command_id,
                InstanceId=instance_id,
            )

        except ClientError as exc:

            code = exc.response.get(
                "Error", {}
            ).get("Code")

            if code == "InvocationDoesNotExist":

                return {
                    "Status": "Pending",
                    "ResponseCode": -1,
                }

            raise AWSClientError(
                "Unable to retrieve SSM command result"
            ) from exc

        except BotoCoreError as exc:

            raise AWSClientError(
                "SSM command result unconfirmed"
            ) from exc

    def wait_for_command(
        self,
        command_id,
        instance_id,
        budget_seconds=None,
    ):

        budget = self.execution_timeout

        if budget_seconds is not None:

            budget = min(
                budget,
                budget_seconds,
            )

        started = time.monotonic()

        deadline = started + max(0, budget)

        while True:

            remaining = deadline - time.monotonic()

            # Reserve time for the next AWS API request.
            if remaining < 10:

                break

            response = self.get_command_result(
                command_id,
                instance_id,
            )

            status = response.get(
                "Status", "Pending"
            )

            if status in self.TERMINAL_STATUSES:

                response_code = response.get(
                    "ResponseCode"
                )

                return {
                    "command_id": command_id,
                    "instance_id": instance_id,
                    "status": status,
                    "success": (
                        status == "Success"
                        and response_code == 0
                    ),
                    "response_code": response_code,
                    "stdout": response.get(
                        "StandardOutputContent", ""
                    ),
                    "stderr": response.get(
                        "StandardErrorContent", ""
                    ),
                    "duration_seconds": round(
                        time.monotonic() - started,
                        2,
                    ),
                }

            remaining = deadline - time.monotonic()

            if remaining < (
                self.poll_interval + 10
            ):

                break

            time.sleep(self.poll_interval)

        return {
            "command_id": command_id,
            "instance_id": instance_id,
            "status": "PollingTimeout",
            "success": False,
            "response_code": None,
            "stdout": "",
            "stderr": (
                "Remote execution may still be active"
            ),
            "duration_seconds": round(
                time.monotonic() - started,
                2,
            ),
        }
