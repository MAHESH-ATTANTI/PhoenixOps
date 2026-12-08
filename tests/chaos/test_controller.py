import json
from datetime import datetime, timezone
from unittest.mock import Mock

import pytest

from automation.chaos.controller import ExperimentController
from automation.chaos.health import HealthResult
from automation.chaos.safety import ChaosSafetyError


HOST = "phoenixops-web-1"
SCENARIO = "nginx_stop"
TIMESTAMP = "2026-12-03T10:00:00Z"


@pytest.fixture
def controller(tmp_path):
    instance = ExperimentController(
        state_directory=tmp_path / "state",
        results_directory=tmp_path / "results",
        lock_directory=tmp_path / "locks",
    )

    instance.preflight.inspect = Mock(
        return_value={"ready": True}
    )

    instance.preflight.health = Mock()

    instance.preflight.health.check.return_value = (
        HealthResult(True, 200, True, "Healthy")
    )

    instance.correlator.correlate = Mock(
        return_value={
            "incident_id": "test-incident",
            "hard_failure_at": "2026-12-03T10:02:00Z",
            "command_dispatched_at": (
                "2026-12-03T10:02:01Z"
            ),
            "recovery_verified_at": (
                "2026-12-03T10:02:15Z"
            ),
            "attempts": 1,
            "success": True,
        }
    )

    return instance


def test_successful_recovery(controller, monkeypatch):
    from datetime import datetime, timezone
    from automation.chaos import controller as controller_module

    class FixedDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            value = datetime.fromisoformat(
                TIMESTAMP.replace("Z", "+00:00")
            )
            return value.astimezone(tz or timezone.utc)

    monkeypatch.setattr(
        controller_module,
        "datetime",
        FixedDatetime,
    )

    result = controller.wait_for_recovery(
        HOST, SCENARIO, TIMESTAMP
    )

    assert result["success"] is True
    assert result["attempts"] == 1
    assert result["recovery_time_seconds"] == 135


def test_reference_failure(controller, monkeypatch):
    from datetime import datetime, timezone
    from automation.chaos import controller as controller_module

    class FixedDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            value = datetime.fromisoformat(
                TIMESTAMP.replace("Z", "+00:00")
            )
            return value.astimezone(tz or timezone.utc)

    monkeypatch.setattr(
        controller_module,
        "datetime",
        FixedDatetime,
    )

    controller.preflight.health.check.return_value = (
        HealthResult(False, 503, False, "Unavailable")
    )

    with pytest.raises(ChaosSafetyError):
        controller.wait_for_recovery(
            HOST, SCENARIO, TIMESTAMP
        )


def test_recovery_timeout(controller):
    controller.correlator.correlate.return_value = None

    controller.clock = Mock(
        side_effect=[0, 481]
    )

    result = controller.wait_for_recovery(
        HOST, SCENARIO, TIMESTAMP
    )

    assert result["success"] is False
    assert result["recovery_time_seconds"] is None


def test_save_result(controller):
    path = controller.save_result(
        "experiment-001",
        {"success": True},
    )

    assert path.exists()

    assert json.loads(
        path.read_text()
    )["success"] is True


def test_result_overwrite_rejected(controller):
    controller.save_result(
        "experiment-001",
        {"success": True},
    )

    with pytest.raises(FileExistsError):
        controller.save_result(
            "experiment-001",
            {"success": False},
        )


def test_preflight_rejection(controller):
    controller.preflight.inspect.return_value = {
        "ready": False
    }

    inject = Mock()

    with pytest.raises(ChaosSafetyError):
        controller.run(
            HOST, SCENARIO, True, inject
        )

    inject.assert_not_called()


def test_confirmation_required(controller):
    inject = Mock()

    with pytest.raises(ChaosSafetyError):
        controller.run(
            HOST, SCENARIO, False, inject
        )

    inject.assert_not_called()


def test_unapproved_scenario(controller):
    inject = Mock()

    with pytest.raises(ChaosSafetyError):
        controller.run(
            HOST,
            "unsupported_fault_scenario",
            True,
            inject,
        )

    inject.assert_not_called()


def test_successful_experiment(controller):
    controller.wait_for_recovery = Mock(
        return_value={"success": True}
    )

    result = controller.run(
        HOST,
        SCENARIO,
        True,
        lambda: datetime.now(
            timezone.utc
        ).isoformat(),
    )

    assert result["success"] is True
    assert not controller.lock.path.exists()

    assert len(
        list(controller.results_directory.glob("*.json"))
    ) == 1


def test_failed_experiment_preserves_lock(controller):
    controller.wait_for_recovery = Mock(
        return_value={"success": False}
    )

    with pytest.raises(ChaosSafetyError):
        controller.run(
            HOST,
            SCENARIO,
            True,
            lambda: datetime.now(
                timezone.utc
            ).isoformat(),
        )

    assert controller.lock.path.exists()


def test_invalid_fault_timestamp(controller):
    with pytest.raises(ChaosSafetyError):
        controller.run(
            HOST,
            SCENARIO,
            True,
            lambda: TIMESTAMP,
        )

    assert controller.lock.path.exists()