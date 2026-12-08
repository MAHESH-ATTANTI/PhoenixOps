
"""HTTP recovery verification for PhoenixOps."""

import time
import ipaddress
import http.client

from dataclasses import dataclass
from typing import Optional

from .config import Config


@dataclass(frozen=True)
class VerificationResult:

    success: bool
    attempts: int
    http_status: Optional[int]
    content_verified: bool
    duration_seconds: float
    reason: str


class RecoveryVerifier:

    MAX_RESPONSE_BYTES = 1024 * 1024

    def __init__(
        self,
        config: Config,
        sleep=time.sleep,
        clock=time.monotonic,
    ):

        self.port = config.get(
            "verification", "port"
        )

        self.path = config.get(
            "verification", "path"
        )

        self.expected_status = config.get(
            "verification", "expected_status"
        )

        self.expected_content = config.get(
            "verification", "expected_content"
        )

        self.timeout = config.get(
            "verification", "timeout_seconds"
        )

        self.max_attempts = config.get(
            "verification", "max_attempts"
        )

        self.retry_interval = config.get(
            "verification", "retry_interval_seconds"
        )

        self.sleep = sleep
        self.clock = clock

    def _check_http(self, address, timeout):

        connection = http.client.HTTPConnection(
            address,
            port=self.port,
            timeout=timeout,
        )

        try:

            connection.request(
                "GET",
                self.path,
                headers={
                    "User-Agent": "PhoenixOps-Verifier/1.0",
                    "Connection": "close",
                },
            )

            response = connection.getresponse()

            status = response.status

            if status != self.expected_status:

                return (
                    False,
                    status,
                    False,
                    f"Unexpected HTTP status: {status}",
                )

            body = response.read(
                self.MAX_RESPONSE_BYTES + 1
            )

            if len(body) > self.MAX_RESPONSE_BYTES:

                return (
                    False,
                    status,
                    False,
                    "Response exceeds size limit",
                )

            content_verified = (
                self.expected_content.encode("utf-8")
                in body
            )

            if not content_verified:

                return (
                    False,
                    status,
                    False,
                    "Expected content not found",
                )

            return (
                True,
                status,
                True,
                "HTTP recovery verified",
            )

        except (
            OSError,
            http.client.HTTPException,
        ) as exc:

            return (
                False,
                None,
                False,
                f"HTTP request failed: {type(exc).__name__}",
            )

        finally:

            connection.close()

    def verify(
        self,
        address: str,
        budget_seconds: float = 30,
    ) -> VerificationResult:

        try:

            ip = ipaddress.IPv4Address(address)

        except (ValueError, TypeError) as exc:

            raise ValueError(
                "Invalid IPv4 address"
            ) from exc

        allowed_network = ipaddress.IPv4Network(
            "10.0.1.0/24"
        )

        if (
            ip not in allowed_network
            or ip == allowed_network.network_address
            or ip == allowed_network.broadcast_address
        ):

            raise ValueError(
                "Address outside approved web subnet"
            )

        if budget_seconds <= 0:

            raise ValueError(
                "Verification budget must be positive"
            )

        start = self.clock()
        deadline = start + budget_seconds

        attempts = 0
        status = None
        content_verified = False
        reason = "Verification budget exhausted"

        for attempt in range(
            1, self.max_attempts + 1
        ):

            remaining = deadline - self.clock()

            if remaining <= 0:

                break

            attempts = attempt

            timeout = min(
                self.timeout,
                remaining,
            )

            (
                success,
                status,
                content_verified,
                reason,
            ) = self._check_http(
                str(ip),
                timeout,
            )

            if success:

                return VerificationResult(
                    True,
                    attempts,
                    status,
                    content_verified,
                    round(self.clock() - start, 2),
                    reason,
                )

            if attempt == self.max_attempts:

                break

            remaining = deadline - self.clock()

            if remaining <= self.retry_interval:

                reason = (
                    "Insufficient verification budget"
                )

                break

            self.sleep(self.retry_interval)

        return VerificationResult(
            False,
            attempts,
            status,
            content_verified,
            round(self.clock() - start, 2),
            reason,
        )
