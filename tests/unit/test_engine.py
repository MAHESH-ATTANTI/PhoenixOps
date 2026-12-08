
"""Unit tests for central remediation orchestration."""

from unittest.mock import Mock

import pytest

from automation.remediation.config import Config
from automation.remediation.engine import RemediationEngine
from automation.remediation.state import StateManager
from automation.remediation.incident_logger import IncidentLogger
from automation.remediation.escalation import EscalationManager
from automation.remediation.aws_client import AWSClientError
from automation.remediation.discovery import DiscoveryError
from automation.remediation.verification import VerificationResult


HOST = "phoenixops-web-1"


@pytest.fixture
def engine(tmp_path):

    config = Config()

    aws = Mock()
    discovery = Mock()
    verifier = Mock()

    state = StateManager(
        config,
        state_directory=tmp_path / "state",
        lock_directory=tmp_path / "locks",
    )

    logger = IncidentLogger(
        config,
        log_path=tmp_path / "incidents.jsonl",
    )

    escalation = EscalationManager(
        config,
        logger,
    )

    discovery.resolve_host.return_value = {
        "instance_id": "i-test-instance",
        "private_ip": "10.0.1.217",
    }

    aws.send_remediation_command.return_value = (
        "test-command-id"
    )

    aws.wait_for_command.return_value = {
        "status": "Success",
        "success": True,
        "response_code": 0,
        "duration_seconds": 5,
    }

    verifier.verify.return_value = (
        VerificationResult(
            True,
            1,
            200,
            True,
            0.5,
            "Recovery verified",
        )
    )

    return RemediationEngine(
        config,
        aws,
        discovery,
        state,
        logger,
        verifier,
        escalation,
    )


def process(engine):

    return engine.process(
        HOST,
        "HTTP Availability",
        "CRITICAL",
        "HARD",
    )


def test_successful_recovery(engine):

    result = process(engine)

    assert result.success is True
    assert result.status == "RECOVERED"
    assert result.attempts == 1

    engine.aws.send_remediation_command.assert_called_once()

    assert engine.state.read_state(HOST)[
        "status"
    ] == "success"


def test_soft_failure_ignored(engine):

    result = engine.process(
        HOST,
        "HTTP Availability",
        "CRITICAL",
        "SOFT",
    )

    assert result.status == "IGNORED"

    engine.aws.send_remediation_command.assert_not_called()


def test_unauthorized_host(engine):

    result = engine.process(
        "phoenixops-control",
        "HTTP Availability",
        "CRITICAL",
        "HARD",
    )

    assert result.status == "IGNORED"

    engine.discovery.resolve_host.assert_not_called()

    engine.aws.send_remediation_command.assert_not_called()


def test_cpu_escalation(engine):

    result = engine.process(
        HOST,
        "CPU Utilization",
        "CRITICAL",
        "HARD",
    )

    assert result.status == "ESCALATED"

    engine.aws.send_remediation_command.assert_not_called()


def test_cooldown_prevents_duplicate(engine):

    first = process(engine)
    second = process(engine)

    assert first.status == "RECOVERED"
    assert second.status == "SKIPPED"

    engine.aws.send_remediation_command.assert_called_once()


def test_concurrent_lock_prevents_dispatch(engine):

    with engine.state.host_lock(HOST) as acquired:

        assert acquired is True

        result = process(engine)

    assert result.status == "SKIPPED"

    engine.aws.send_remediation_command.assert_not_called()


def test_discovery_failure(engine):

    engine.discovery.resolve_host.side_effect = (
        DiscoveryError("Target not found")
    )

    result = process(engine)

    assert result.status == "ESCALATED"

    engine.aws.send_remediation_command.assert_not_called()


def test_unconfirmed_dispatch(engine):

    engine.aws.send_remediation_command.side_effect = (
        AWSClientError("Unconfirmed dispatch")
    )

    result = process(engine)

    assert result.status == "ESCALATED"

    assert engine.state.read_state(HOST)[
        "status"
    ] == "pending"

    engine.aws.send_remediation_command.assert_called_once()


def test_polling_timeout(engine):

    engine.aws.wait_for_command.return_value = {
        "status": "PollingTimeout",
        "success": False,
        "response_code": None,
    }

    result = process(engine)

    assert result.status == "ESCALATED"

    assert engine.state.read_state(HOST)[
        "status"
    ] == "pending"

    engine.aws.send_remediation_command.assert_called_once()


def test_pending_execution_blocks_dispatch(engine):

    with engine.state.host_lock(HOST):

        engine.state.mark_started(HOST)

    result = process(engine)

    assert result.status == "SKIPPED"

    engine.aws.send_remediation_command.assert_not_called()


def test_verification_failure(engine):

    engine.verifier.verify.return_value = (
        VerificationResult(
            False,
            3,
            503,
            False,
            10,
            "HTTP recovery failed",
        )
    )

    result = process(engine)

    assert result.status == "ESCALATED"

    assert engine.state.read_state(HOST)[
        "status"
    ] == "failed"


def test_confirmed_execution_failure(engine):

    engine.retry.sleep = lambda seconds: None

    engine.aws.wait_for_command.return_value = {
        "status": "Failed",
        "success": False,
        "response_code": 1,
    }

    result = process(engine)

    assert result.status == "ESCALATED"
    assert result.attempts == 3

    assert engine.state.read_state(HOST)[
        "status"
    ] == "failed"

    assert (
        engine.aws.send_remediation_command.call_count
        == 3
    )


def test_successful_retry(engine):

    engine.retry.sleep = lambda seconds: None

    engine.aws.wait_for_command.side_effect = [
        {
            "status": "Failed",
            "success": False,
            "response_code": 1,
        },
        {
            "status": "Success",
            "success": True,
            "response_code": 0,
        },
    ]

    result = process(engine)

    assert result.status == "RECOVERED"
    assert result.attempts == 2


def test_polling_budget_forwarded(engine):

    process(engine)

    kwargs = engine.aws.wait_for_command.call_args.kwargs

    assert 0 < kwargs["budget_seconds"] <= 210


def test_pending_target_persisted(engine):

    engine.aws.send_remediation_command.side_effect = (
        AWSClientError("Unconfirmed dispatch")
    )

    process(engine)

    record = engine.state.read_state(HOST)

    assert record["status"] == "pending"
    assert record["instance_id"] == "i-test-instance"
    assert record["incident_id"]
    assert record["command_id"] is None


def test_timeout_not_retried(engine):

    engine.aws.wait_for_command.return_value = {
        "status": "TimedOut",
        "success": False,
        "response_code": -1,
    }

    result = process(engine)

    assert result.status == "ESCALATED"
    assert result.attempts == 1

    assert engine.state.read_state(HOST)[
        "status"
    ] == "pending"
