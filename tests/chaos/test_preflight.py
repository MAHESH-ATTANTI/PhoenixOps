import json
from unittest.mock import Mock

import pytest

from automation.chaos.health import HealthResult
from automation.chaos.preflight import ExperimentPreflight
from automation.chaos.safety import ChaosSafetyError


HOST = "phoenixops-web-1"


@pytest.fixture
def preflight(tmp_path):
    controller = ExperimentPreflight(
        state_directory=tmp_path,
        clock=lambda: 2000,
    )

    controller.health = Mock()

    controller.health.check.return_value = HealthResult(
        True, 200, True, "Healthy"
    )

    return controller


def write_state(controller, **updates):
    state = {
        "hostname": HOST,
        "status": "success",
        "last_attempt": 1000,
    }

    state.update(updates)

    path = controller.state_directory / f"{HOST}.json"

    path.write_text(
        json.dumps(state),
        encoding="utf-8",
    )


def test_ready(preflight):
    write_state(preflight)

    result = preflight.inspect(HOST)

    assert result["ready"] is True
    assert result["cooldown_remaining"] == 0


def test_active_cooldown(preflight):
    write_state(preflight, last_attempt=1800)

    result = preflight.inspect(HOST)

    assert result["ready"] is False
    assert result["cooldown_remaining"] == 400


def test_pending_remediation(preflight):
    write_state(preflight, status="pending")

    result = preflight.inspect(HOST)

    assert result["ready"] is False
    assert result["pending_remediation"] is True


def test_unhealthy_target(preflight):
    write_state(preflight)

    preflight.health.check.side_effect = [
        HealthResult(False, 503, False, "Unavailable"),
        HealthResult(True, 200, True, "Healthy"),
    ]

    assert preflight.inspect(HOST)["ready"] is False


def test_unhealthy_reference(preflight):
    write_state(preflight)

    preflight.health.check.side_effect = [
        HealthResult(True, 200, True, "Healthy"),
        HealthResult(False, 503, False, "Unavailable"),
    ]

    assert preflight.inspect(HOST)["ready"] is False


def test_missing_state(preflight):
    with pytest.raises(ChaosSafetyError):
        preflight.inspect(HOST)


@pytest.mark.parametrize(
    "updates",
    [
        {"status": "unknown"},
        {"hostname": "phoenixops-control"},
        {"last_attempt": -1},
        {"last_attempt": "invalid"},
        {"last_attempt": float("nan")},
    ],
)
def test_invalid_state(preflight, updates):
    write_state(preflight, **updates)

    with pytest.raises(ChaosSafetyError):
        preflight.inspect(HOST)


def test_reference_target_rejected(preflight):
    with pytest.raises(ChaosSafetyError):
        preflight.inspect("phoenixops-web-2")