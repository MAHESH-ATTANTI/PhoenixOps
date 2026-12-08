import json
import math
import platform

from pathlib import Path
from statistics import mean


HISTORICAL_REPORT = (
    Path(__file__).resolve().parents[2]
    / "docs"
    / "test-results"
    / "phase-13"
    / "experiment-results.json"
)

from dashboard.config import CHAOS_RESULTS_DIR as LIVE_REPORT_DIRECTORY

METRIC_FIELDS = (
    "detection_time_seconds",
    "recovery_time_seconds",
    "confirmation_time_seconds",
    "dispatch_delay_seconds",
    "remediation_duration_seconds",
)

PUBLIC_FIELDS = (
    "experiment_id",
    "incident_id",
    "scenario",
    "hostname",
    "fault_injected_at",
    "failure_detected_at",
    "hard_failure_at",
    "command_dispatched_at",
    "recovery_verified_at",
    "success",
    "attempts",
    "recovery_mode",
    "report_generation",
    "execution_mode",
    *METRIC_FIELDS,
)


def valid_number(value):
    return (
        type(value) in (int, float)
        and math.isfinite(value)
        and value >= 0
    )


def read_json(path):
    with Path(path).open(
        "r",
        encoding="utf-8-sig",
    ) as file:
        return json.load(file)


def normalize_report(report):
    if not isinstance(report, dict):
        return None

    if not isinstance(
        report.get("experiment_id"), str
    ):
        return None

    if type(report.get("success")) is not bool:
        return None

    if not isinstance(report.get("scenario"), str):
        return None

    result = {
        key: report.get(key)
        for key in PUBLIC_FIELDS
    }

    for key in METRIC_FIELDS:
        if not valid_number(result[key]):
            result[key] = None

    return result


def load_experiments(
    historical_path=None,
    live_directory=None,
):
    historical_path = Path(
        historical_path or HISTORICAL_REPORT
    )

    reports = {}
    errors = 0
    historical_available = False
    live_available = False

    try:
        historical = read_json(historical_path)

        if not isinstance(historical, list):
            raise ValueError("Expected report list")

        historical_available = True

        for raw in historical:
            report = normalize_report(raw)

            if report is None:
                errors += 1
                continue

            report["source"] = "historical"
            reports[report["experiment_id"]] = report

    except (OSError, ValueError):
        errors += 1

    if live_directory is None:
        if platform.system() == "Linux":
            live_directory = LIVE_REPORT_DIRECTORY

    if live_directory is not None:
        try:
            paths = list(
                Path(live_directory).iterdir()
            )

            live_available = True

            for path in paths:
                if (
                    path.suffix != ".json"
                    or path.is_symlink()
                    or not path.is_file()
                ):
                    continue

                try:
                    report = normalize_report(
                        read_json(path)
                    )

                    if report is None:
                        errors += 1
                        continue

                    report["source"] = "live_report"

                    reports[
                        report["experiment_id"]
                    ] = report

                except (OSError, ValueError):
                    errors += 1

        except OSError:
            errors += 1

    experiments = sorted(
        reports.values(),
        key=lambda item: str(
            item.get("fault_injected_at") or ""
        ),
    )

    return {
        "available": (
            historical_available or live_available
        ),
        "historical_available": historical_available,
        "live_available": live_available,
        "read_errors": errors,
        "experiments": experiments,
    }


def calculate_mean(experiments, field):
    values = [
        item[field]
        for item in experiments
        if valid_number(item.get(field))
    ]

    return round(mean(values), 3) if values else None


def calculate_metrics(experiments):
    total = len(experiments)

    successful = [
        item for item in experiments
        if item["success"] is True
    ]

    return {
        "total_experiments": total,
        "successful_experiments": len(successful),
        "failed_experiments": total - len(successful),

        "success_rate": (
            round(len(successful) / total * 100, 2)
            if total else None
        ),

        "mttd_seconds": calculate_mean(
            experiments,
            "detection_time_seconds",
        ),

        "mttr_seconds": calculate_mean(
            successful,
            "recovery_time_seconds",
        ),

        "mean_remediation_seconds": calculate_mean(
            successful,
            "remediation_duration_seconds",
        ),

        "scenario_count": len({
            item["scenario"]
            for item in experiments
        }),

        "automatic_reports": sum(
            item.get("report_generation")
            == "automatic"
            for item in experiments
        ),

        "reconstructed_reports": sum(
            item.get("report_generation")
            == "historical_reconstruction"
            for item in experiments
        ),
    }


def get_recovery_analytics():
    data = load_experiments()

    return {
        **data,
        "metrics": calculate_metrics(
            data["experiments"]
        ),
    }