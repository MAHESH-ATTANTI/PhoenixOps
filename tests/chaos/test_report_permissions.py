import json
import os
import stat

import pytest

from automation.chaos.controller import ExperimentController


def make_controller(tmp_path):
    return ExperimentController(
        state_directory=tmp_path / "state",
        results_directory=tmp_path / "results",
        lock_directory=tmp_path / "locks",
    )


def test_report_json_content(tmp_path):
    controller = make_controller(tmp_path)

    result = {
        "experiment_id": "test-001",
        "success": True,
    }

    path = controller.save_result("test-001", result)

    assert json.loads(
        path.read_text(encoding="utf-8")
    ) == result


def test_existing_report_not_overwritten(tmp_path):
    controller = make_controller(tmp_path)

    controller.save_result(
        "test-001",
        {"success": True},
    )

    with pytest.raises(FileExistsError):
        controller.save_result(
            "test-001",
            {"success": False},
        )


@pytest.mark.skipif(
    os.name != "posix",
    reason="Linux permission validation",
)
def test_report_permissions(tmp_path):
    controller = make_controller(tmp_path)

    path = controller.save_result(
        "test-001",
        {"success": True},
    )

    mode = stat.S_IMODE(path.stat().st_mode)

    assert mode & 0o007 == 0
    assert mode & 0o020 == 0


def test_missing_nagios_log_returns_none(tmp_path):
    controller = make_controller(tmp_path)

    controller.nagios_parser.log_path = (
        tmp_path / "missing.log"
    )

    assert controller.collect_detection(
        hostname="phoenixops-web-1",
        failure_type="http_availability",
        fault_injected_at="2026-12-03T09:42:18Z",
    ) is None