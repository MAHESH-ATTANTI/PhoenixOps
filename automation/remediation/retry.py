
"""Bounded retry mechanism for PhoenixOps."""

import time
from dataclasses import dataclass
from typing import Callable, Optional

from .config import Config


@dataclass(frozen=True)
class AttemptResult:

    success: bool
    retryable: bool
    reason: str


@dataclass(frozen=True)
class RetryResult:

    success: bool
    attempts: int
    reason: str


class RetryManager:

    def __init__(
        self,
        config: Config,
        sleep: Callable = time.sleep,
        clock: Callable = time.monotonic,
    ):

        self.max_attempts = config.get(
            "remediation", "max_attempts"
        )

        self.initial_backoff = config.get(
            "remediation", "initial_backoff_seconds"
        )

        self.multiplier = config.get(
            "remediation", "backoff_multiplier"
        )

        self.max_backoff = config.get(
            "remediation", "max_backoff_seconds"
        )

        self.sleep = sleep
        self.clock = clock

    def calculate_delay(self, attempt: int) -> int:

        if attempt < 1:
            raise ValueError(
                "Attempt number must be positive"
            )

        delay = self.initial_backoff * (
            self.multiplier ** (attempt - 1)
        )

        return min(delay, self.max_backoff)

    def execute(
        self,
        operation: Callable,
        budget_seconds: float,
        max_attempts: Optional[int] = None,
        minimum_attempt_seconds: float = 1,
    ) -> RetryResult:

        limit = (
            self.max_attempts
            if max_attempts is None
            else min(max_attempts, self.max_attempts)
        )

        if (
            budget_seconds <= 0
            or minimum_attempt_seconds <= 0
            or limit < 1
        ):
            raise ValueError("Invalid retry parameters")

        deadline = self.clock() + budget_seconds
        attempts = 0

        for attempt in range(1, limit + 1):

            remaining = deadline - self.clock()

            if remaining < minimum_attempt_seconds:

                return RetryResult(
                    False,
                    attempts,
                    "Execution budget exhausted",
                )

            attempts = attempt

            result = operation(attempt, remaining)

            if result.success:

                return RetryResult(
                    True,
                    attempts,
                    result.reason,
                )

            if not result.retryable:

                return RetryResult(
                    False,
                    attempts,
                    result.reason,
                )

            if attempt == limit:

                return RetryResult(
                    False,
                    attempts,
                    f"Maximum attempts reached: {result.reason}",
                )

            delay = self.calculate_delay(attempt)

            remaining = deadline - self.clock()

            if remaining < (
                delay + minimum_attempt_seconds
            ):

                return RetryResult(
                    False,
                    attempts,
                    "Insufficient time for another attempt",
                )

            self.sleep(delay)

        return RetryResult(
            False,
            attempts,
            "Retry sequence exhausted",
        )
