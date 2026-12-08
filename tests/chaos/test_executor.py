from unittest.mock import Mock

import pytest

from automation.chaos.executor import (
    FaultExecutor,
    FaultExecutionError,
)
from automation.chaos.safety import ChaosSafetyError


@pytest.fixture
def executor():
    ssm = Mock()
    ec2 = Mock()

    ec2.describe_instances.return_value = {
        "Reservations": [
            {
                "Instances": [
                    {
                        "InstanceId": "i-test123",
                        "PrivateIpAddress": "10.0.1.217",
                    }
                ]
            }
        ]
    }

    ssm.send_command.return_value = {
        "Command": {
            "CommandId": "test-command-id"
        }
    }

    return FaultExecutor(ssm, ec2)


@pytest.fixture
def arguments():
    return {
        "hostname": "phoenixops-web-1",
        "scenario": "nginx_stop",
        "confirmed": True,
        "target_healthy": True,
        "reference_healthy": True,
        "active_faults": 0,
        "cooldown_remaining": 0,
        "pending_remediation": False,
    }


def test_successful_dispatch(executor, arguments):
    result = executor.inject(**arguments)

    assert result.command_id == "test-command-id"

    executor.ssm.send_command.assert_called_once()

    call = executor.ssm.send_command.call_args.kwargs

    assert call["InstanceIds"] == ["i-test123"]
    assert call["DocumentName"] == "AWS-RunShellScript"


@pytest.mark.parametrize(
    "field,value",
    [
        ("hostname", "phoenixops-control"),
        ("hostname", "phoenixops-web-2"),
        ("confirmed", False),
        ("target_healthy", False),
        ("reference_healthy", False),
        ("active_faults", 1),
        ("cooldown_remaining", 100),
        ("pending_remediation", True),
    ],
)
def test_unsafe_dispatch(
    executor, arguments, field, value
):
    arguments[field] = value

    with pytest.raises(ChaosSafetyError):
        executor.inject(**arguments)

    executor.ssm.send_command.assert_not_called()


def test_missing_instance(executor, arguments):
    executor.ec2.describe_instances.return_value = {
        "Reservations": []
    }

    with pytest.raises(FaultExecutionError):
        executor.inject(**arguments)

    executor.ssm.send_command.assert_not_called()


def test_ip_mismatch(executor, arguments):
    executor.ec2.describe_instances.return_value[
        "Reservations"
    ][0]["Instances"][0][
        "PrivateIpAddress"
    ] = "10.0.1.245"

    with pytest.raises(FaultExecutionError):
        executor.inject(**arguments)

    executor.ssm.send_command.assert_not_called()


def test_dispatch_failure(executor, arguments):
    executor.ssm.send_command.side_effect = (
        RuntimeError("SSM unavailable")
    )

    with pytest.raises(FaultExecutionError):
        executor.inject(**arguments)

    executor.ssm.send_command.assert_called_once()


def test_unapproved_scenario(executor, arguments):
    arguments["scenario"] = "nginx_package_removal"

    with pytest.raises(FaultExecutionError):
        executor.inject(**arguments)

    executor.ssm.send_command.assert_not_called()