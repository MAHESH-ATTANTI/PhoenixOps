import http.client
import ipaddress
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class HealthResult:
    healthy: bool
    status_code: Optional[int]
    content_verified: bool
    reason: str


class HealthChecker:
    def __init__(
        self,
        timeout=3,
        expected_status=200,
        expected_content="PhoenixOps",
    ):
        self.timeout = timeout
        self.expected_status = expected_status
        self.expected_content = expected_content.encode(
            "utf-8"
        )

    def check(self, private_ip):
        allowed_network = ipaddress.ip_network(
            "10.0.1.0/24"
        )

        try:
            address = ipaddress.ip_address(private_ip)
        except ValueError:
            return HealthResult(
                False, None, False, "Invalid IP address"
            )

        if address not in allowed_network.hosts():
            return HealthResult(
                False, None, False, "IP outside allowed network"
            )

        connection = http.client.HTTPConnection(
            private_ip,
            port=80,
            timeout=self.timeout,
        )

        try:
            connection.request(
                "GET",
                "/",
                headers={
                    "Connection": "close",
                    "User-Agent": "PhoenixOps-Chaos/1.0",
                },
            )

            response = connection.getresponse()
            body = response.read(1048577)

            content_verified = (
                len(body) <= 1048576
                and self.expected_content in body
            )

            healthy = (
                response.status == self.expected_status
                and content_verified
            )

            return HealthResult(
                healthy=healthy,
                status_code=response.status,
                content_verified=content_verified,
                reason=(
                    "Healthy"
                    if healthy
                    else "HTTP or content verification failed"
                ),
            )

        except (OSError, http.client.HTTPException):
            return HealthResult(
                False,
                None,
                False,
                "HTTP connection failed",
            )

        finally:
            connection.close()