
"""Unit tests for the PhoenixOps CLI."""

import json

from unittest.mock import patch

import pytest

from automation.remediation.cli import main
from automation.remediation.engine import EngineResult
from automation.remediation.reconciliation import (
    ReconciliationResult,
)


def arguments(
    host="phoenixops-web-1",
    service="HTTP Availability",
    state="CRITICAL",
    state_type="HARD",
):

    return [
        "--host", host,
        "--service", service,
        "--state", state,
        "--state-type", state_type,
    ]


def reconcile_arguments(
    host="phoenixops-web-1",
):

    return [
        "--host", host,
        "--reconcile",
    ]


@pytest.mark.parametrize(
    "service,expected",
    [
        ("HTTP Availability", "remediate"),
        ("HTTP Content Integrity", "remediate"),
        ("CPU Utilization", "escalate"),
        ("Disk Usage", "escalate"),
        ("Host Reachability", "escalate"),
        ("Unsupported Service", "ignore"),
    ],
)
def test_dry_run_actions(
    capsys,
    service,
    expected,
):

    exit_code = main(
        arguments(service=service)
    )

    output = json.loads(
        capsys.readouterr().out
    )

    assert exit_code == 0
    assert output["mode"] == "DRY_RUN"
    assert output["action"] == expected


def test_soft_failure_ignored(capsys):

    exit_code = main(
        arguments(state_type="SOFT")
    )

    output = json.loads(
        capsys.readouterr().out
    )

    assert exit_code == 0
    assert output["action"] == "ignore"


def test_unauthorized_host(capsys):

    exit_code = main(
        arguments(host="phoenixops-control")
    )

    output = json.loads(
        capsys.readouterr().out
    )

    assert exit_code == 0
    assert output["action"] == "ignore"
    assert output["reason"] == "Unauthorized host"


def test_invalid_state():

    with pytest.raises(SystemExit) as exc:

        main(arguments(state="INVALID"))

    assert exc.value.code == 2


def test_missing_arguments():

    with pytest.raises(SystemExit) as exc:

        main([])

    assert exc.value.code == 2


def test_missing_event_arguments():

    with pytest.raises(SystemExit) as exc:

        main(["--host", "phoenixops-web-1"])

    assert exc.value.code == 2


@patch("automation.remediation.cli.build_engine")
def test_dry_run_never_builds_engine(
    build_engine,
):

    assert main(arguments()) == 0

    build_engine.assert_not_called()


@patch("automation.remediation.cli.is_linux", return_value=False)
@patch("automation.remediation.cli.build_engine")
def test_non_linux_execution_blocked(
    build_engine,
    is_linux,
):

    exit_code = main(
        arguments() + ["--execute"]
    )

    assert exit_code == 2

    build_engine.assert_not_called()


@patch("automation.remediation.cli.is_linux", return_value=True)
@patch("automation.remediation.cli.build_engine")
def test_live_execution_success(
    build_engine,
    is_linux,
    capsys,
):

    engine = build_engine.return_value

    engine.process.return_value = EngineResult(
        success=True,
        status="RECOVERED",
        incident_id="test-incident",
        reason="Recovery verified",
        attempts=1,
    )

    exit_code = main(
        arguments() + ["--execute"]
    )

    output = json.loads(
        capsys.readouterr().out
    )

    assert exit_code == 0
    assert output["mode"] == "LIVE"
    assert output["status"] == "RECOVERED"

    engine.process.assert_called_once_with(
        "phoenixops-web-1",
        "HTTP Availability",
        "CRITICAL",
        "HARD",
    )


@patch("automation.remediation.cli.is_linux", return_value=True)
@patch("automation.remediation.cli.build_engine")
def test_live_execution_failure(
    build_engine,
    is_linux,
    capsys,
):

    engine = build_engine.return_value

    engine.process.return_value = EngineResult(
        success=False,
        status="ESCALATED",
        incident_id="test-incident",
        reason="Recovery failed",
        attempts=3,
    )

    exit_code = main(
        arguments() + ["--execute"]
    )

    output = json.loads(
        capsys.readouterr().out
    )

    assert exit_code == 1
    assert output["status"] == "ESCALATED"


@patch("automation.remediation.cli.is_linux", return_value=True)
@patch("automation.remediation.cli.build_engine")
def test_live_execution_exception(
    build_engine,
    is_linux,
    capsys,
):

    build_engine.side_effect = RuntimeError(
        "Sensitive internal error"
    )

    exit_code = main(
        arguments() + ["--execute"]
    )

    output = json.loads(
        capsys.readouterr().err
    )

    assert exit_code == 1
    assert output["status"] == "ERROR"
    assert output["error_type"] == "RuntimeError"

    assert "Sensitive internal error" not in output["message"]


@patch("automation.remediation.cli.is_linux", return_value=False)
@patch("automation.remediation.cli.build_reconciler")
def test_non_linux_reconciliation_blocked(
    build_reconciler,
    is_linux,
):

    assert main(reconcile_arguments()) == 2

    build_reconciler.assert_not_called()


@patch("automation.remediation.cli.is_linux", return_value=True)
@patch("automation.remediation.cli.build_reconciler")
def test_unauthorized_reconciliation(
    build_reconciler,
    is_linux,
):

    exit_code = main(
        reconcile_arguments(
            host="phoenixops-control"
        )
    )

    assert exit_code == 2

    build_reconciler.assert_not_called()


@pytest.mark.parametrize(
    "resolved,status,expected_exit",
    [
        (True, "RECONCILED", 0),
        (False, "NOT_PENDING", 0),
        (False, "UNCONFIRMED", 1),
        (False, "MANUAL_REVIEW", 1),
        (False, "LOCKED", 1),
    ],
)
@patch("automation.remediation.cli.is_linux", return_value=True)
@patch("automation.remediation.cli.build_reconciler")
def test_reconciliation_results(
    build_reconciler,
    is_linux,
    capsys,
    resolved,
    status,
    expected_exit,
):

    reconciler = build_reconciler.return_value

    reconciler.reconcile.return_value = (
        ReconciliationResult(
            resolved=resolved,
            status=status,
            reason="Test reconciliation result",
        )
    )

    exit_code = main(
        reconcile_arguments()
    )

    output = json.loads(
        capsys.readouterr().out
    )

    assert exit_code == expected_exit
    assert output["mode"] == "RECONCILE"
    assert output["status"] == status
    assert output["resolved"] == resolved

    reconciler.reconcile.assert_called_once_with(
        "phoenixops-web-1"
    )


def test_conflicting_modes():

    with pytest.raises(SystemExit) as exc:

        main(
            arguments()
            + ["--execute", "--reconcile"]
        )

    assert exc.value.code == 2


def test_reconciliation_rejects_event_arguments():

    with pytest.raises(SystemExit) as exc:

        main(
            arguments() + ["--reconcile"]
        )

    assert exc.value.code == 2


def test_missing_configuration(
    tmp_path,
    capsys,
):

    exit_code = main(
        arguments() + [
            "--config",
            str(tmp_path / "missing.json"),
        ]
    )

    output = json.loads(
        capsys.readouterr().err
    )

    assert exit_code == 1

    assert output["error_type"] == (
        "ConfigurationError"
    )
