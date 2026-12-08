
"""Unit tests for PhoenixOps incident logging."""

import json
import uuid

from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor

import pytest

from automation.remediation.config import Config

from automation.remediation.incident_logger import (
    IncidentLogger,
    IncidentLogError,
)


HOST = "phoenixops-web-1"


@pytest.fixture
def logger(tmp_path):

    return IncidentLogger(
        Config(),
        log_path=tmp_path / "incidents.jsonl",
    )


def read_records(logger):

    return [
        json.loads(line)
        for line in logger.log_path.read_text(
            encoding="utf-8"
        ).splitlines()
    ]


def test_incident_id(logger):

    incident_id = logger.new_incident_id()

    assert uuid.UUID(incident_id).version == 4


def test_unique_incident_ids(logger):

    first = logger.new_incident_id()
    second = logger.new_incident_id()

    assert first != second


def test_log_creation(logger):

    logger.log(
        logger.new_incident_id(),
        HOST,
        "FAILURE_DETECTED",
        "HTTP service unavailable",
    )

    assert logger.log_path.exists()
    assert len(read_records(logger)) == 1


def test_record_fields(logger):

    incident_id = logger.new_incident_id()

    record = logger.log(
        incident_id,
        HOST,
        "FAILURE_CLASSIFIED",
        "HTTP availability failure",
        service="HTTP Availability",
        failure_type="http_availability",
    )

    assert record["project"] == "PhoenixOps"
    assert record["environment"] == "dev"
    assert record["schema_version"] == 1
    assert record["hostname"] == HOST
    assert record["incident_id"] == incident_id
    assert record["service"] == "HTTP Availability"

    assert record["failure_type"] == (
        "http_availability"
    )

    assert record["level"] == "INFO"


def test_utc_timestamp(logger):

    record = logger.log(
        logger.new_incident_id(),
        HOST,
        "FAILURE_DETECTED",
        "Test event",
    )

    timestamp = datetime.fromisoformat(
        record["timestamp"].replace(
            "Z", "+00:00"
        )
    )

    assert timestamp.utcoffset() == timedelta(0)


def test_append_records(logger):

    incident_id = logger.new_incident_id()

    logger.log(
        incident_id,
        HOST,
        "FAILURE_DETECTED",
        "Failure detected",
    )

    logger.log(
        incident_id,
        HOST,
        "RECOVERY_VERIFIED",
        "Recovery successful",
    )

    records = read_records(logger)

    assert len(records) == 2

    assert records[0]["event"] == (
        "FAILURE_DETECTED"
    )

    assert records[1]["event"] == (
        "RECOVERY_VERIFIED"
    )

    assert all(
        r["incident_id"] == incident_id
        for r in records
    )


def test_structured_details(logger):

    logger.log(
        logger.new_incident_id(),
        HOST,
        "COMMAND_DISPATCHED",
        "SSM command submitted",
        details={
            "command_id": "test-command-id",
            "attempt": 1,
            "duration_seconds": 5.2,
        },
    )

    record = read_records(logger)[0]

    assert record["details"]["attempt"] == 1

    assert record["details"]["command_id"] == (
        "test-command-id"
    )

    assert record["details"][
        "duration_seconds"
    ] == 5.2


def test_invalid_log_level(logger):

    with pytest.raises(IncidentLogError):

        logger.log(
            logger.new_incident_id(),
            HOST,
            "TEST",
            "Invalid level",
            level="INVALID",
        )


def test_missing_incident_id(logger):

    with pytest.raises(IncidentLogError):

        logger.log(
            "",
            HOST,
            "TEST",
            "Missing incident ID",
        )


def test_invalid_details(logger):

    with pytest.raises(IncidentLogError):

        logger.log(
            logger.new_incident_id(),
            HOST,
            "TEST",
            "Invalid details",
            details="not-a-dictionary",
        )


def test_multiline_message(logger):

    logger.log(
        logger.new_incident_id(),
        HOST,
        "TEST",
        "First line\nSecond line",
    )

    records = read_records(logger)

    assert len(records) == 1

    assert records[0]["message"] == (
        "First line\nSecond line"
    )


def test_concurrent_logging(logger):

    def write_event(number):

        logger.log(
            logger.new_incident_id(),
            HOST,
            "TEST_EVENT",
            "Concurrent write",
            details={"number": number},
        )

    with ThreadPoolExecutor(
        max_workers=4
    ) as executor:

        list(executor.map(
            write_event,
            range(20),
        ))

    records = read_records(logger)

    assert len(records) == 20

    assert {
        r["details"]["number"]
        for r in records
    } == set(range(20))
