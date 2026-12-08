from unittest.mock import patch

import pytest

from automation.chaos.health import HealthChecker


@pytest.mark.parametrize(
    "status,content,expected",
    [
        (200, b"Welcome to PhoenixOps", True),
        (200, b"Incorrect content", False),
        (404, b"PhoenixOps", False),
        (503, b"Service unavailable", False),
    ],
)
def test_http_health(status, content, expected):
    with patch(
        "automation.chaos.health.http.client.HTTPConnection"
    ) as connection:
        client = connection.return_value
        response = client.getresponse.return_value

        response.status = status
        response.read.return_value = content

        result = HealthChecker().check("10.0.1.217")

        assert result.healthy is expected
        client.close.assert_called_once()


def test_connection_failure():
    with patch(
        "automation.chaos.health.http.client.HTTPConnection"
    ) as connection:
        client = connection.return_value
        client.request.side_effect = OSError("Unavailable")

        result = HealthChecker().check("10.0.1.217")

        assert result.healthy is False
        assert result.status_code is None


@pytest.mark.parametrize(
    "address",
    [
        "8.8.8.8",
        "192.168.1.10",
        "invalid-address",
        "10.0.1.0",
        "10.0.1.255",
    ],
)
def test_invalid_target_address(address):
    with patch(
        "automation.chaos.health.http.client.HTTPConnection"
    ) as connection:
        result = HealthChecker().check(address)

        assert result.healthy is False
        connection.assert_not_called()