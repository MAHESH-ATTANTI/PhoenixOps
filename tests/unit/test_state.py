
"""Unit tests for PhoenixOps state management."""

import pytest

from automation.remediation.config import Config

from automation.remediation.state import (
    StateManager,
    StateError,
)


HOST = "phoenixops-web-1"
SECOND_HOST = "phoenixops-web-2"


class FakeClock:

    def __init__(self):
        self.now = 1000

    def clock(self):
        return self.now


@pytest.fixture
def timer():

    return FakeClock()


@pytest.fixture
def manager(tmp_path, timer):

    return StateManager(
        Config(),
        state_directory=tmp_path / "state",
        lock_directory=tmp_path / "locks",
        clock=timer.clock,
    )


def test_initial_state(manager):

    assert manager.read_state(HOST) == {}
    assert manager.cooldown_remaining(HOST) == 0
    assert manager.can_remediate(HOST)[0] is True


def test_lock_acquisition(manager):

    with manager.host_lock(HOST) as acquired:

        assert acquired is True


def test_duplicate_lock_rejected(manager):

    with manager.host_lock(HOST) as first:

        assert first is True

        with manager.host_lock(HOST) as second:

            assert second is False


def test_lock_released(manager):

    with manager.host_lock(HOST) as acquired:

        assert acquired is True

    with manager.host_lock(HOST) as acquired:

        assert acquired is True


def test_independent_host_locks(manager):

    with manager.host_lock(HOST) as first:

        with manager.host_lock(
            SECOND_HOST
        ) as second:

            assert first is True
            assert second is True


def test_pending_state(manager):

    with manager.host_lock(HOST):

        manager.mark_started(HOST)

        state = manager.read_state(HOST)

        assert state["status"] == "pending"
        assert state["last_attempt"] == 1000
        assert manager.can_remediate(HOST)[0] is False


def test_command_id_persistence(manager):

    with manager.host_lock(HOST):

        manager.mark_started(HOST)

        manager.mark_dispatched(
            HOST, "test-command-id"
        )

        state = manager.read_state(HOST)

        assert state["command_id"] == (
            "test-command-id"
        )


def test_cooldown_active(manager, timer):

    with manager.host_lock(HOST):

        manager.mark_started(HOST)
        manager.mark_finished(HOST, True)

        timer.now += 100

        assert manager.cooldown_remaining(HOST) == 500
        assert manager.can_remediate(HOST)[0] is False


def test_cooldown_expired(manager, timer):

    with manager.host_lock(HOST):

        manager.mark_started(HOST)
        manager.mark_finished(HOST, True)

        timer.now += 600

        assert manager.cooldown_remaining(HOST) == 0
        assert manager.can_remediate(HOST)[0] is True


def test_unconfirmed_execution_blocks(
    manager, timer
):

    with manager.host_lock(HOST):

        manager.mark_started(HOST)

        timer.now += 1200

        allowed, reason = manager.can_remediate(
            HOST
        )

        assert allowed is False
        assert "unconfirmed" in reason


def test_failed_execution_state(manager):

    with manager.host_lock(HOST):

        manager.mark_started(HOST)
        manager.mark_finished(HOST, False)

        state = manager.read_state(HOST)

        assert state["status"] == "failed"
        assert manager.can_remediate(HOST)[0] is False


def test_unauthorized_host(manager):

    with pytest.raises(StateError):

        with manager.host_lock(
            "phoenixops-control"
        ):
            pass


def test_corrupted_state(manager):

    path = manager.state_directory / (
        f"{HOST}.json"
    )

    path.write_text(
        "invalid-json",
        encoding="utf-8",
    )

    with pytest.raises(StateError):

        manager.can_remediate(HOST)


def test_state_persistence(manager, timer):

    with manager.host_lock(HOST):

        manager.mark_started(HOST)
        manager.mark_finished(HOST, True)

    restored = StateManager(
        Config(),
        state_directory=manager.state_directory,
        lock_directory=manager.lock_directory,
        clock=timer.clock,
    )

    assert restored.read_state(HOST)[
        "status"
    ] == "success"

    assert restored.cooldown_remaining(HOST) == 600


def test_lock_released_after_exception(manager):

    with pytest.raises(RuntimeError):

        with manager.host_lock(HOST) as acquired:

            assert acquired is True

            raise RuntimeError("Simulated failure")

    with manager.host_lock(HOST) as acquired:

        assert acquired is True


def test_duplicate_start_rejected(manager):

    with manager.host_lock(HOST):

        manager.mark_started(HOST)

        with pytest.raises(StateError):

            manager.mark_started(HOST)
