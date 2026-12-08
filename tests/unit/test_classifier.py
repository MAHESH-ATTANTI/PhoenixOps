
"""Unit tests for PhoenixOps failure classification."""

import pytest

from automation.remediation.config import Config

from automation.remediation.classifier import (
    FailureClassifier,
    FailureType,
)


@pytest.fixture
def classifier():

    return FailureClassifier(Config())


@pytest.mark.parametrize(
    "service,expected",
    [
        (
            "HTTP Availability",
            FailureType.HTTP_AVAILABILITY,
        ),
        (
            "HTTP Content Integrity",
            FailureType.HTTP_CONTENT_DRIFT,
        ),
        (
            "CPU Utilization",
            FailureType.HIGH_CPU,
        ),
        (
            "Disk Usage",
            FailureType.DISK_PRESSURE,
        ),
        (
            "Host Reachability",
            FailureType.HOST_UNREACHABLE,
        ),
    ],
)
def test_supported_failures(
    classifier,
    service,
    expected,
):

    result = classifier.classify(
        "phoenixops-web-1",
        service,
        "CRITICAL",
        "HARD",
    )

    assert result.failure_type == expected
    assert result.eligible is True


@pytest.mark.parametrize(
    "state,state_type",
    [
        ("CRITICAL", "SOFT"),
        ("OK", "HARD"),
        ("WARNING", "HARD"),
        ("UNKNOWN", "HARD"),
    ],
)
def test_ignored_states(
    classifier,
    state,
    state_type,
):

    result = classifier.classify(
        "phoenixops-web-1",
        "HTTP Availability",
        state,
        state_type,
    )

    assert result.failure_type == FailureType.IGNORED
    assert result.eligible is False


def test_unauthorized_host(classifier):

    result = classifier.classify(
        "phoenixops-control",
        "HTTP Availability",
        "CRITICAL",
        "HARD",
    )

    assert result.eligible is False
    assert result.reason == "Unauthorized host"


def test_unknown_service(classifier):

    result = classifier.classify(
        "phoenixops-web-1",
        "Unsupported Service",
        "CRITICAL",
        "HARD",
    )

    assert result.failure_type == FailureType.UNKNOWN
    assert result.eligible is False


def test_disabled_engine():

    config = Config()

    config.data["remediation"]["enabled"] = False

    classifier = FailureClassifier(config)

    result = classifier.classify(
        "phoenixops-web-1",
        "HTTP Availability",
        "CRITICAL",
        "HARD",
    )

    assert result.eligible is False
    assert result.reason == "Remediation engine disabled"
