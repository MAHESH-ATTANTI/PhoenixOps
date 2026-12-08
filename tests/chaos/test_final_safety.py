from unittest.mock import Mock

import pytest

from automation.chaos.controller import ExperimentController
from automation.chaos.safety import ChaosSafetyError
from automation.chaos.scenarios import get_scenario


def build_controller(tmp_path):
    return ExperimentController(
        state_directory=str(tmp_path / "state"),
        results_directory=str(tmp_path / "results"),
        lock_directory=str(tmp_path / "locks"),
    )


def test_rejected_preflight_releases_lock(tmp_path):
    controller = build_controller(tmp_path)

    controller.preflight.inspect = Mock(
        return_value={"ready": False}
    )

    inject = Mock()

    with pytest.raises(
        ChaosSafetyError,
        match="Experiment preflight failed",
    ):
        controller.run(
            hostname="phoenixops-web-1",
            scenario="nginx_stop",
            confirmed=True,
            inject_fault=inject,
        )

    inject.assert_not_called()
    assert not controller.lock.path.exists()


def test_uncertain_injection_preserves_lock(tmp_path):
    controller = build_controller(tmp_path)

    controller.preflight.inspect = Mock(
        return_value={"ready": True}
    )

    inject = Mock(
        side_effect=TimeoutError("Operator timeout")
    )

    with pytest.raises(TimeoutError):
        controller.run(
            hostname="phoenixops-web-1",
            scenario="nginx_stop",
            confirmed=True,
            inject_fault=inject,
        )

    assert controller.lock.path.exists()


def test_package_removal_command():
    scenario = get_scenario("nginx_package_removal")

    assert scenario.commands == (
        "apt-get remove -y nginx nginx-core",
    )

    assert scenario.expected_failure == "http_availability"


def test_package_removal_passes_scenario_gate(tmp_path):
    controller = build_controller(tmp_path)

    controller.preflight.inspect = Mock(
        return_value={"ready": False}
    )

    inject = Mock()

    with pytest.raises(
        ChaosSafetyError,
        match="Experiment preflight failed",
    ):
        controller.run(
            hostname="phoenixops-web-1",
            scenario="nginx_package_removal",
            confirmed=True,
            inject_fault=inject,
        )

    inject.assert_not_called()
    assert not controller.lock.path.exists()
