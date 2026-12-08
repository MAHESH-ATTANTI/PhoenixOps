
"""Unit tests for bounded AWS execution."""

from unittest.mock import Mock, patch

import pytest

from botocore.exceptions import ClientError

from automation.remediation.config import Config

from automation.remediation.aws_client import (
    AWSClient,
    AWSClientError,
)


@pytest.fixture
def aws():

    session = Mock()

    return AWSClient(
        Config(),
        session=session,
    )


def test_dispatch_success(aws):

    aws.ssm_dispatch.send_command.return_value = {
        "Command": {
            "CommandId": "test-command-id"
        }
    }

    assert aws.send_remediation_command(
        "i-test"
    ) == "test-command-id"


def test_dispatch_not_retried(aws):

    aws.ssm_dispatch.send_command.side_effect = (
        ClientError(
            {"Error": {"Code": "AccessDenied"}},
            "SendCommand",
        )
    )

    with pytest.raises(AWSClientError):

        aws.send_remediation_command("i-test")

    aws.ssm_dispatch.send_command.assert_called_once()


def test_invocation_not_found(aws):

    aws.ssm.get_command_invocation.side_effect = (
        ClientError(
            {
                "Error": {
                    "Code": "InvocationDoesNotExist"
                }
            },
            "GetCommandInvocation",
        )
    )

    result = aws.get_command_result(
        "test-command",
        "i-test",
    )

    assert result["Status"] == "Pending"


def test_successful_polling(aws):

    aws.ssm.get_command_invocation.return_value = {
        "Status": "Success",
        "ResponseCode": 0,
    }

    result = aws.wait_for_command(
        "test-command",
        "i-test",
        budget_seconds=30,
    )

    assert result["success"] is True


def test_insufficient_polling_budget(aws):

    result = aws.wait_for_command(
        "test-command",
        "i-test",
        budget_seconds=5,
    )

    assert result["status"] == "PollingTimeout"

    aws.ssm.get_command_invocation.assert_not_called()


def test_failed_execution(aws):

    aws.ssm.get_command_invocation.return_value = {
        "Status": "Failed",
        "ResponseCode": 1,
    }

    result = aws.wait_for_command(
        "test-command",
        "i-test",
        budget_seconds=30,
    )

    assert result["success"] is False
    assert result["status"] == "Failed"


def test_polling_deadline(aws):

    now = [0]

    def clock():
        return now[0]

    def sleep(seconds):
        now[0] += seconds

    aws.ssm.get_command_invocation.return_value = {
        "Status": "InProgress"
    }

    with patch(
        "automation.remediation.aws_client.time.monotonic",
        side_effect=clock,
    ), patch(
        "automation.remediation.aws_client.time.sleep",
        side_effect=sleep,
    ):

        result = aws.wait_for_command(
            "test-command",
            "i-test",
            budget_seconds=20,
        )

    assert result["status"] == "PollingTimeout"

    assert (
        aws.ssm.get_command_invocation.call_count
        == 3
    )


def test_sdk_retries_disabled(aws):

    for call in aws.session.client.call_args_list:

        sdk_config = call.kwargs["config"]

        assert (
            sdk_config.retries["total_max_attempts"]
            == 1
        )
