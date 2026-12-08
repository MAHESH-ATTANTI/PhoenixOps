
"""Unit tests for PhoenixOps failure escalation."""

import json

from unittest.mock import Mock

import pytest

from botocore.exceptions import ClientError

from automation.remediation.config import Config

from automation.remediation.incident_logger import (
    IncidentLogger,
)

from automation.remediation.escalation import (
    EscalationManager,
)


TOPIC_ARN = (
    "arn:aws:sns:ap-southeast-2:"
    "123456789012:phoenixops-test"
)


@pytest.fixture
def config():

    configuration = Config()

    configuration.data["escalation"] = {
        "enabled": True,
        "sns_enabled": False,
        "sns_topic_arn": None,
    }

    return configuration


@pytest.fixture
def logger(config, tmp_path):

    return IncidentLogger(
        config,
        log_path=tmp_path / "incidents.jsonl",
    )


@pytest.fixture
def sns():

    client = Mock()

    client.publish.return_value = {
        "MessageId": "test-message-id"
    }

    return client


def enable_sns(config):

    config.data["escalation"]["sns_enabled"] = True

    config.data["escalation"][
        "sns_topic_arn"
    ] = TOPIC_ARN


def escalate(manager):

    return manager.escalate(
        incident_id="test-incident-id",
        hostname="phoenixops-web-1",
        service="HTTP Availability",
        failure_type="http_availability",
        reason="Recovery verification failed",
        attempts=3,
        command_id="test-command-id",
    )


def read_records(logger):

    return [
        json.loads(line)
        for line in logger.log_path.read_text(
            encoding="utf-8"
        ).splitlines()
    ]


def test_local_escalation(config, logger):

    manager = EscalationManager(
        config, logger
    )

    result = escalate(manager)

    assert result.escalated is True
    assert result.notification_sent is False


def test_escalation_record(config, logger):

    manager = EscalationManager(
        config, logger
    )

    escalate(manager)

    records = read_records(logger)

    assert records[0]["event"] == (
        "ESCALATION_REQUIRED"
    )

    assert records[0]["level"] == "ERROR"

    assert records[0]["details"]["attempts"] == 3

    assert records[0]["details"]["command_id"] == (
        "test-command-id"
    )


def test_sns_disabled(config, logger, sns):

    config.data["escalation"]["sns_enabled"] = False

    manager = EscalationManager(
        config, logger, sns
    )

    result = escalate(manager)

    assert result.notification_sent is False

    sns.publish.assert_not_called()


def test_escalation_disabled(config, logger, sns):

    config.data["escalation"]["enabled"] = False

    manager = EscalationManager(
        config, logger, sns
    )

    result = escalate(manager)

    assert result.escalated is False

    sns.publish.assert_not_called()


def test_missing_topic(config, logger, sns):

    config.data["escalation"]["sns_enabled"] = True

    config.data["escalation"]["sns_topic_arn"] = None

    manager = EscalationManager(
        config, logger, sns
    )

    result = escalate(manager)

    assert result.escalated is True
    assert result.notification_sent is False

    sns.publish.assert_not_called()


def test_missing_sns_client(config, logger):

    enable_sns(config)

    manager = EscalationManager(
        config, logger
    )

    result = escalate(manager)

    assert result.notification_sent is False
    assert result.reason == "Invalid SNS configuration"


def test_invalid_topic_region(config, logger, sns):

    enable_sns(config)

    config.data["escalation"][
        "sns_topic_arn"
    ] = TOPIC_ARN.replace(
        "ap-southeast-2",
        "us-east-1",
    )

    manager = EscalationManager(
        config, logger, sns
    )

    result = escalate(manager)

    assert result.notification_sent is False

    sns.publish.assert_not_called()


def test_successful_sns_publish(config, logger, sns):

    enable_sns(config)

    manager = EscalationManager(
        config, logger, sns
    )

    result = escalate(manager)

    assert result.escalated is True
    assert result.notification_sent is True

    assert result.message_id == (
        "test-message-id"
    )

    sns.publish.assert_called_once()


def test_sns_payload(config, logger, sns):

    enable_sns(config)

    manager = EscalationManager(
        config, logger, sns
    )

    escalate(manager)

    arguments = sns.publish.call_args.kwargs

    payload = json.loads(arguments["Message"])

    assert arguments["TopicArn"] == TOPIC_ARN

    assert payload["project"] == "PhoenixOps"

    assert payload["hostname"] == (
        "phoenixops-web-1"
    )

    assert payload["attempts"] == 3

    assert payload["incident_id"] == (
        "test-incident-id"
    )


def test_sns_publish_failure(config, logger, sns):

    enable_sns(config)

    sns.publish.side_effect = ClientError(
        {
            "Error": {
                "Code": "AuthorizationError",
                "Message": "Access denied",
            }
        },
        "Publish",
    )

    manager = EscalationManager(
        config, logger, sns
    )

    result = escalate(manager)

    assert result.escalated is True
    assert result.notification_sent is False

    sns.publish.assert_called_once()

    records = read_records(logger)

    assert records[-1]["event"] == (
        "NOTIFICATION_UNCONFIRMED"
    )


def test_notification_record(config, logger, sns):

    enable_sns(config)

    manager = EscalationManager(
        config, logger, sns
    )

    escalate(manager)

    records = read_records(logger)

    assert records[-1]["event"] == (
        "NOTIFICATION_PUBLISHED"
    )

    assert records[-1]["details"]["message_id"] == (
        "test-message-id"
    )


def test_missing_message_id(config, logger, sns):

    enable_sns(config)

    sns.publish.return_value = {}

    manager = EscalationManager(
        config, logger, sns
    )

    result = escalate(manager)

    assert result.notification_sent is False

    assert result.reason == (
        "SNS publication unconfirmed"
    )
