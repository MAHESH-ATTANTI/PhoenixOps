import json

from dashboard.services.metrics import (
    calculate_metrics,
    load_experiments,
    normalize_report,
    valid_number,
)


def make_report(experiment_id="test-001"):
    return {
        "experiment_id": experiment_id,
        "scenario": "nginx_stop",
        "hostname": "phoenixops-web-1",
        "success": True,
        "detection_time_seconds": 20,
        "recovery_time_seconds": 150,
        "remediation_duration_seconds": 10,
        "report_generation": "automatic",
    }


def test_calculate_metrics():
    result = calculate_metrics([
        make_report()
    ])

    assert result["success_rate"] == 100
    assert result["mttd_seconds"] == 20
    assert result["mttr_seconds"] == 150
    assert result["mean_remediation_seconds"] == 10


def test_empty_metrics():
    result = calculate_metrics([])

    assert result["total_experiments"] == 0
    assert result["success_rate"] is None
    assert result["mttr_seconds"] is None


def test_failed_experiment():
    successful = make_report()

    failed = {
        **make_report("test-002"),
        "success": False,
        "recovery_time_seconds": None,
    }

    result = calculate_metrics([
        successful,
        failed,
    ])

    assert result["success_rate"] == 50
    assert result["failed_experiments"] == 1
    assert result["mttr_seconds"] == 150


def test_missing_duration():
    report = make_report()
    report["detection_time_seconds"] = None

    result = calculate_metrics([report])

    assert result["mttd_seconds"] is None


def test_invalid_numbers():
    assert not valid_number(True)
    assert not valid_number(-1)
    assert not valid_number(float("nan"))
    assert not valid_number(float("inf"))


def test_invalid_report():
    assert normalize_report({}) is None


def test_report_deduplication(tmp_path):
    historical = tmp_path / "historical.json"

    historical.write_text(
        json.dumps([make_report()]),
        encoding="utf-8",
    )

    live = tmp_path / "live"
    live.mkdir()

    (live / "test-001.json").write_text(
        json.dumps(make_report()),
        encoding="utf-8",
    )

    result = load_experiments(
        historical_path=historical,
        live_directory=live,
    )

    assert len(result["experiments"]) == 1

    assert result["experiments"][0][
        "source"
    ] == "live_report"


def test_missing_report(tmp_path):
    result = load_experiments(
        historical_path=tmp_path / "missing.json",
        live_directory=tmp_path / "missing",
    )

    assert result["available"] is False
    assert result["experiments"] == []