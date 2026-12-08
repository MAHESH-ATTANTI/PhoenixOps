from datetime import datetime

import pytest

from automation.chaos.nagios_parser import NagiosLogParser


HOST = "phoenixops-web-1"
FAULT_TIME = "2026-12-03T09:42:18Z"

BASE_EPOCH = int(
    datetime.fromisoformat(
        FAULT_TIME.replace("Z", "+00:00")
    ).timestamp()
)


def make_alert(
    offset=16,
    hostname=HOST,
    service="HTTP Availability",
    state="CRITICAL",
    state_type="SOFT",
    attempt=1,
):
    return (
        f"[{BASE_EPOCH + offset}] SERVICE ALERT: "
        f"{hostname};{service};{state};"
        f"{state_type};{attempt};Test output\n"
    )


def make_parser(tmp_path, lines):
    path = tmp_path / "nagios.log"

    path.write_text(
        "".join(lines),
        encoding="utf-8",
    )

    return NagiosLogParser(path)


def detect(
    parser,
    failure_type="http_availability",
    timeout=480,
):
    return parser.find_first_detection(
        hostname=HOST,
        failure_type=failure_type,
        fault_injected_at=FAULT_TIME,
        recovery_timeout=timeout,
    )


def test_first_soft_detection(tmp_path):
    parser = make_parser(
        tmp_path,
        [make_alert()],
    )

    assert detect(parser) == "2026-12-03T09:42:34Z"


def test_earliest_detection_selected(tmp_path):
    parser = make_parser(
        tmp_path,
        [
            make_alert(offset=76, attempt=2),
            make_alert(offset=16),
        ],
    )

    assert detect(parser) == "2026-12-03T09:42:34Z"


def test_hard_detection_fallback(tmp_path):
    parser = make_parser(
        tmp_path,
        [
            make_alert(
                offset=136,
                state_type="HARD",
                attempt=3,
            ),
        ],
    )

    assert detect(parser) == "2026-12-03T09:44:34Z"


def test_other_host_ignored(tmp_path):
    parser = make_parser(
        tmp_path,
        [
            make_alert(
                hostname="phoenixops-web-2"
            ),
        ],
    )

    assert detect(parser) is None


def test_previous_incident_ignored(tmp_path):
    parser = make_parser(
        tmp_path,
        [make_alert(offset=-60)],
    )

    assert detect(parser) is None


def test_future_incident_ignored(tmp_path):
    parser = make_parser(
        tmp_path,
        [make_alert(offset=481)],
    )

    assert detect(parser) is None


def test_ok_state_ignored(tmp_path):
    parser = make_parser(
        tmp_path,
        [make_alert(state="OK")],
    )

    assert detect(parser) is None


def test_unrelated_service_ignored(tmp_path):
    parser = make_parser(
        tmp_path,
        [
            make_alert(
                service="CPU Utilization"
            ),
        ],
    )

    assert detect(parser) is None


def test_cross_service_detection(tmp_path):
    parser = make_parser(
        tmp_path,
        [
            make_alert(
                service="HTTP Content Integrity"
            ),
        ],
    )

    assert detect(parser) == "2026-12-03T09:42:34Z"


def test_content_drift_strict_matching(tmp_path):
    parser = make_parser(
        tmp_path,
        [make_alert()],
    )

    assert detect(
        parser,
        failure_type="http_content_drift",
    ) is None


def test_malformed_log_ignored(tmp_path):
    parser = make_parser(
        tmp_path,
        [
            "Invalid log entry\n",
            "[123] Invalid service alert\n",
            make_alert().rstrip("\n"),
        ],
    )

    assert detect(parser) is None


def test_custom_timeout(tmp_path):
    parser = make_parser(
        tmp_path,
        [make_alert(offset=120)],
    )

    assert detect(parser, timeout=60) is None


def test_missing_log_file(tmp_path):
    parser = NagiosLogParser(
        tmp_path / "missing.log"
    )

    with pytest.raises(FileNotFoundError):
        detect(parser)


def test_unsupported_failure_type(tmp_path):
    parser = make_parser(tmp_path, [])

    with pytest.raises(ValueError):
        detect(
            parser,
            failure_type="unknown_failure",
        )


def test_invalid_timeout(tmp_path):
    parser = make_parser(tmp_path, [])

    with pytest.raises(ValueError):
        detect(parser, timeout=0)