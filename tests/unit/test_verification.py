
"""Unit tests for PhoenixOps recovery verification."""

from unittest.mock import Mock, patch

import pytest

from automation.remediation.config import Config

from automation.remediation.verification import (
    RecoveryVerifier,
)


ADDRESS = "10.0.1.217"


class FakeClock:

    def __init__(self):

        self.now = 0
        self.delays = []

    def clock(self):

        return self.now

    def sleep(self, seconds):

        self.delays.append(seconds)
        self.now += seconds


@pytest.fixture
def timer():

    return FakeClock()


@pytest.fixture
def verifier(timer):

    return RecoveryVerifier(
        Config(),
        sleep=timer.sleep,
        clock=timer.clock,
    )


def mock_response(status, body):

    response = Mock()

    response.status = status
    response.read.return_value = body

    return response


@patch(
    "automation.remediation.verification."
    "http.client.HTTPConnection"
)
def test_successful_verification(
    connection_class,
    verifier,
):

    connection = connection_class.return_value

    connection.getresponse.return_value = (
        mock_response(
            200,
            b"<html>PhoenixOps</html>",
        )
    )

    result = verifier.verify(ADDRESS)

    assert result.success is True
    assert result.attempts == 1
    assert result.http_status == 200
    assert result.content_verified is True

    connection.close.assert_called_once()


@patch(
    "automation.remediation.verification."
    "http.client.HTTPConnection"
)
def test_unexpected_http_status(
    connection_class,
    verifier,
):

    connection = connection_class.return_value

    connection.getresponse.return_value = (
        mock_response(503, b"Unavailable")
    )

    result = verifier.verify(ADDRESS)

    assert result.success is False
    assert result.http_status == 503
    assert result.attempts == 3


@patch(
    "automation.remediation.verification."
    "http.client.HTTPConnection"
)
def test_content_drift(
    connection_class,
    verifier,
):

    connection = connection_class.return_value

    connection.getresponse.return_value = (
        mock_response(
            200,
            b"Unauthorized content",
        )
    )

    result = verifier.verify(ADDRESS)

    assert result.success is False
    assert result.content_verified is False
    assert result.http_status == 200


@patch(
    "automation.remediation.verification."
    "http.client.HTTPConnection"
)
def test_connection_refused(
    connection_class,
    verifier,
):

    connection = connection_class.return_value

    connection.request.side_effect = (
        ConnectionRefusedError()
    )

    result = verifier.verify(ADDRESS)

    assert result.success is False
    assert result.attempts == 3
    assert result.http_status is None


@patch(
    "automation.remediation.verification."
    "http.client.HTTPConnection"
)
def test_request_timeout(
    connection_class,
    verifier,
):

    connection = connection_class.return_value

    connection.request.side_effect = (
        TimeoutError()
    )

    result = verifier.verify(ADDRESS)

    assert result.success is False
    assert result.attempts == 3


@patch(
    "automation.remediation.verification."
    "http.client.HTTPConnection"
)
def test_recovery_on_second_attempt(
    connection_class,
    verifier,
    timer,
):

    connection = connection_class.return_value

    connection.getresponse.side_effect = [
        mock_response(503, b"Unavailable"),
        mock_response(200, b"PhoenixOps"),
    ]

    result = verifier.verify(ADDRESS)

    assert result.success is True
    assert result.attempts == 2
    assert timer.delays == [5]


@patch(
    "automation.remediation.verification."
    "http.client.HTTPConnection"
)
def test_retry_interval(
    connection_class,
    verifier,
    timer,
):

    connection = connection_class.return_value

    connection.getresponse.return_value = (
        mock_response(500, b"Error")
    )

    result = verifier.verify(ADDRESS)

    assert result.attempts == 3
    assert timer.delays == [5, 5]


@patch(
    "automation.remediation.verification."
    "http.client.HTTPConnection"
)
def test_insufficient_budget(
    connection_class,
    verifier,
    timer,
):

    connection = connection_class.return_value

    connection.getresponse.return_value = (
        mock_response(503, b"Unavailable")
    )

    result = verifier.verify(
        ADDRESS,
        budget_seconds=3,
    )

    assert result.success is False
    assert result.attempts == 1
    assert timer.delays == []


@patch(
    "automation.remediation.verification."
    "http.client.HTTPConnection"
)
def test_timeout_respects_budget(
    connection_class,
    verifier,
):

    connection = connection_class.return_value

    connection.getresponse.return_value = (
        mock_response(200, b"PhoenixOps")
    )

    verifier.verify(
        ADDRESS,
        budget_seconds=2,
    )

    assert (
        connection_class.call_args.kwargs["timeout"]
        == 2
    )


def test_invalid_ip_address(verifier):

    with pytest.raises(ValueError):

        verifier.verify("invalid-address")


def test_external_ip_rejected(verifier):

    with pytest.raises(ValueError):

        verifier.verify("8.8.8.8")


def test_metadata_address_rejected(verifier):

    with pytest.raises(ValueError):

        verifier.verify("169.254.169.254")


def test_invalid_budget(verifier):

    with pytest.raises(ValueError):

        verifier.verify(
            ADDRESS,
            budget_seconds=0,
        )


@patch(
    "automation.remediation.verification."
    "http.client.HTTPConnection"
)
def test_redirect_not_followed(
    connection_class,
    verifier,
):

    connection = connection_class.return_value

    connection.getresponse.return_value = (
        mock_response(302, b"Redirect")
    )

    result = verifier.verify(ADDRESS)

    assert result.success is False
    assert result.http_status == 302


@patch(
    "automation.remediation.verification."
    "http.client.HTTPConnection"
)
def test_oversized_response(
    connection_class,
    verifier,
):

    connection = connection_class.return_value

    body = b"x" * (
        verifier.MAX_RESPONSE_BYTES + 1
    )

    connection.getresponse.return_value = (
        mock_response(200, body)
    )

    result = verifier.verify(ADDRESS)

    assert result.success is False
    assert result.reason == (
        "Response exceeds size limit"
    )
