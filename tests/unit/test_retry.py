
"""Unit tests for PhoenixOps retry mechanism."""

import pytest
from unittest.mock import Mock

from automation.remediation.config import Config

from automation.remediation.retry import (
    AttemptResult,
    RetryManager,
)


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
def manager(timer):

    return RetryManager(
        Config(),
        sleep=timer.sleep,
        clock=timer.clock,
    )


def test_backoff_sequence(manager):

    assert manager.calculate_delay(1) == 5
    assert manager.calculate_delay(2) == 10
    assert manager.calculate_delay(3) == 20


def test_maximum_backoff(manager):

    assert manager.calculate_delay(4) == 30
    assert manager.calculate_delay(5) == 30


def test_invalid_attempt(manager):

    with pytest.raises(ValueError):
        manager.calculate_delay(0)


def test_first_attempt_success(manager, timer):

    operation = Mock(
        return_value=AttemptResult(
            True, False, "Success"
        )
    )

    result = manager.execute(operation, 100)

    assert result.success is True
    assert result.attempts == 1
    assert timer.delays == []
    assert operation.call_count == 1


def test_second_attempt_success(manager, timer):

    operation = Mock(
        side_effect=[
            AttemptResult(
                False, True, "Confirmed failure"
            ),
            AttemptResult(
                True, False, "Success"
            ),
        ]
    )

    result = manager.execute(operation, 100)

    assert result.success is True
    assert result.attempts == 2
    assert timer.delays == [5]


def test_maximum_attempts(manager, timer):

    operation = Mock(
        return_value=AttemptResult(
            False, True, "Confirmed failure"
        )
    )

    result = manager.execute(operation, 100)

    assert result.success is False
    assert result.attempts == 3
    assert operation.call_count == 3
    assert timer.delays == [5, 10]


def test_unconfirmed_execution(manager, timer):

    operation = Mock(
        return_value=AttemptResult(
            False, False, "SSM execution unconfirmed"
        )
    )

    result = manager.execute(operation, 100)

    assert result.success is False
    assert result.attempts == 1
    assert operation.call_count == 1
    assert timer.delays == []


def test_insufficient_retry_budget(manager, timer):

    operation = Mock(
        return_value=AttemptResult(
            False, True, "Confirmed failure"
        )
    )

    result = manager.execute(
        operation,
        budget_seconds=6,
        minimum_attempt_seconds=2,
    )

    assert result.success is False
    assert result.attempts == 1
    assert timer.delays == []
    assert operation.call_count == 1


def test_budget_exhausted(manager, timer):

    def operation(attempt, remaining):

        timer.now += 10

        return AttemptResult(
            False, True, "Confirmed failure"
        )

    result = manager.execute(
        operation,
        budget_seconds=10,
    )

    assert result.success is False
    assert result.attempts == 1
    assert timer.delays == []


def test_policy_attempt_limit(manager):

    operation = Mock(
        return_value=AttemptResult(
            False, True, "Confirmed failure"
        )
    )

    result = manager.execute(
        operation,
        budget_seconds=100,
        max_attempts=2,
    )

    assert result.attempts == 2
    assert operation.call_count == 2


def test_invalid_budget(manager):

    with pytest.raises(ValueError):
        manager.execute(Mock(), 0)


def test_operation_exception_not_retried(manager):

    operation = Mock(
        side_effect=RuntimeError(
            "Uncertain dispatch"
        )
    )

    with pytest.raises(RuntimeError):
        manager.execute(operation, 100)

    assert operation.call_count == 1
