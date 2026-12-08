from unittest.mock import patch

import pytest

from automation.chaos.cli import operator_injection


@patch("automation.chaos.cli.select.select")
@patch("automation.chaos.cli.sys.stdin")
def test_valid_operator_timestamp(mock_stdin, mock_select):
    mock_select.return_value = ([mock_stdin], [], [])

    mock_stdin.readline.return_value = (
        "2026-12-03T09:42:18.354669Z\n"
    )

    assert operator_injection() == (
        "2026-12-03T09:42:18.354669Z"
    )


@patch("automation.chaos.cli.select.select")
def test_operator_timeout(mock_select):
    mock_select.return_value = ([], [], [])

    with pytest.raises(TimeoutError):
        operator_injection()


@patch("automation.chaos.cli.select.select")
@patch("automation.chaos.cli.sys.stdin")
def test_empty_operator_timestamp(mock_stdin, mock_select):
    mock_select.return_value = ([mock_stdin], [], [])
    mock_stdin.readline.return_value = "\n"

    with pytest.raises(ValueError):
        operator_injection()


@patch("automation.chaos.cli.select.select")
@patch("automation.chaos.cli.sys.stdin")
def test_operator_end_of_input(mock_stdin, mock_select):
    mock_select.return_value = ([mock_stdin], [], [])
    mock_stdin.readline.return_value = ""

    with pytest.raises(ValueError):
        operator_injection()


@patch("automation.chaos.cli.select.select")
@patch("automation.chaos.cli.sys.stdin")
def test_operator_timeout_configuration(
    mock_stdin,
    mock_select,
):
    mock_select.return_value = ([], [], [])

    with pytest.raises(TimeoutError):
        operator_injection()

    mock_select.assert_called_once_with(
        [mock_stdin],
        [],
        [],
        60,
    )