
"""Unit tests for pending-command reconciliation."""

from unittest.mock import Mock

import pytest

from automation.remediation.config import Config
from automation.remediation.state import StateManager
from automation.remediation.incident_logger import IncidentLogger
from automation.remediation.aws_client import AWSClientError

from automation.remediation.reconciliation import (
    PendingReconciler,
)


HOST = "phoenixops-web-1"


@pytest.fixture
def reconciler(tmp_path):

    config = Config()

    state = StateManager(
        config,
        state_directory=tmp_path / "state",
        lock_directory=tmp_path / "locks",
    )

    logger = IncidentLogger(
        config,
        log_path=tmp_path / "incidents.jsonl",
    )

    return PendingReconciler(
        Mock(),
        state,
        logger,
    )


def prepare_pending(
    reconciler,
    command_id="test-command",
):

    with reconciler.state.host_lock(HOST):

        reconciler.state.mark_started(HOST)

        record = reconciler.state.read_state(HOST)

        record["instance_id"] = "i-test"
        record["incident_id"] = "test-incident"
        record["command_id"] = command_id

        reconciler.state.write_state(
            HOST,
            record,
        )


def test_no_pending_command(reconciler):

    result = reconciler.reconcile(HOST)

    assert result.status == "NOT_PENDING"

    reconciler.aws.get_command_result.assert_not_called()


def test_missing_command_id(reconciler):

    prepare_pending(
        reconciler,
        command_id=None,
    )

    result = reconciler.reconcile(HOST)

    assert result.status == "MANUAL_REVIEW"

    assert reconciler.state.read_state(HOST)[
        "status"
    ] == "pending"


@pytest.mark.parametrize(
    "status",
    ["Success", "Failed", "Cancelled"],
)
def test_terminal_reconciliation(
    reconciler,
    status,
):

    prepare_pending(reconciler)

    reconciler.aws.get_command_result.return_value = {
        "Status": status
    }

    result = reconciler.reconcile(HOST)

    assert result.resolved is True

    assert reconciler.state.read_state(HOST)[
        "status"
    ] == "failed"


@pytest.mark.parametrize(
    "status",
    ["Pending", "InProgress", "TimedOut"],
)
def test_unconfirmed_execution(
    reconciler,
    status,
):

    prepare_pending(reconciler)

    reconciler.aws.get_command_result.return_value = {
        "Status": status
    }

    result = reconciler.reconcile(HOST)

    assert result.resolved is False

    assert reconciler.state.read_state(HOST)[
        "status"
    ] == "pending"


def test_aws_error_preserves_pending(reconciler):

    prepare_pending(reconciler)

    reconciler.aws.get_command_result.side_effect = (
        AWSClientError("AWS unavailable")
    )

    result = reconciler.reconcile(HOST)

    assert result.status == "UNCONFIRMED"

    assert reconciler.state.read_state(HOST)[
        "status"
    ] == "pending"


def test_locked_host(reconciler):

    with reconciler.state.host_lock(HOST):

        result = reconciler.reconcile(HOST)

        assert result.status == "LOCKED"

    reconciler.aws.get_command_result.assert_not_called()
