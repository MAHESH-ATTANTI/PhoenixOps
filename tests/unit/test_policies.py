
"""Unit tests for PhoenixOps remediation policies."""

import pytest

from automation.remediation.config import Config

from automation.remediation.classifier import (
    Classification,
    FailureClassifier,
    FailureType,
)

from automation.remediation.policies import (
    PolicyAction,
    PolicyEngine,
)


@pytest.fixture
def config():

    return Config()


@pytest.fixture
def engine(config):

    return PolicyEngine(config)


@pytest.mark.parametrize(
    "failure_type",
    [
        FailureType.HTTP_AVAILABILITY,
        FailureType.HTTP_CONTENT_DRIFT,
    ],
)
def test_remediation_policy(
    engine,
    config,
    failure_type,
):

    classification = Classification(
        failure_type,
        True,
        "Confirmed failure",
    )

    decision = engine.evaluate(classification)

    assert decision.action == PolicyAction.REMEDIATE

    assert decision.max_attempts == config.get(
        "remediation", "max_attempts"
    )

    assert decision.cooldown_seconds == config.get(
        "remediation", "cooldown_seconds"
    )


@pytest.mark.parametrize(
    "failure_type",
    [
        FailureType.HIGH_CPU,
        FailureType.DISK_PRESSURE,
        FailureType.HOST_UNREACHABLE,
    ],
)
def test_escalation_policy(
    engine,
    failure_type,
):

    classification = Classification(
        failure_type,
        True,
        "Confirmed failure",
    )

    decision = engine.evaluate(classification)

    assert decision.action == PolicyAction.ESCALATE
    assert decision.max_attempts == 0


def test_ineligible_failure(engine):

    classification = Classification(
        FailureType.HTTP_AVAILABILITY,
        False,
        "Event is not HARD CRITICAL",
    )

    decision = engine.evaluate(classification)

    assert decision.action == PolicyAction.IGNORE
    assert decision.max_attempts == 0


def test_unknown_failure(engine):

    classification = Classification(
        FailureType.UNKNOWN,
        True,
        "Unknown failure",
    )

    decision = engine.evaluate(classification)

    assert decision.action == PolicyAction.IGNORE


@pytest.mark.parametrize(
    "service,state,state_type,expected",
    [
        (
            "HTTP Availability",
            "CRITICAL",
            "HARD",
            PolicyAction.REMEDIATE,
        ),
        (
            "HTTP Content Integrity",
            "CRITICAL",
            "HARD",
            PolicyAction.REMEDIATE,
        ),
        (
            "CPU Utilization",
            "CRITICAL",
            "HARD",
            PolicyAction.ESCALATE,
        ),
        (
            "Disk Usage",
            "CRITICAL",
            "HARD",
            PolicyAction.ESCALATE,
        ),
        (
            "HTTP Availability",
            "CRITICAL",
            "SOFT",
            PolicyAction.IGNORE,
        ),
        (
            "Unsupported Service",
            "CRITICAL",
            "HARD",
            PolicyAction.IGNORE,
        ),
    ],
)
def test_classifier_policy_integration(
    config,
    engine,
    service,
    state,
    state_type,
    expected,
):

    classifier = FailureClassifier(config)

    classification = classifier.classify(
        "phoenixops-web-1",
        service,
        state,
        state_type,
    )

    decision = engine.evaluate(classification)

    assert decision.action == expected


def test_unauthorized_host_policy(config, engine):

    classifier = FailureClassifier(config)

    classification = classifier.classify(
        "phoenixops-control",
        "HTTP Availability",
        "CRITICAL",
        "HARD",
    )

    decision = engine.evaluate(classification)

    assert decision.action == PolicyAction.IGNORE
    assert decision.max_attempts == 0
