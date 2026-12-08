import pytest

from automation.chaos.safety import (
    ChaosSafety,
    ChaosSafetyError,
)


@pytest.fixture
def safety():
    return ChaosSafety()


@pytest.fixture
def valid_execution():
    return {
        "hostname": "phoenixops-web-1",
        "scenario": "nginx_stop",
        "confirmed": True,
        "target_healthy": True,
        "reference_healthy": True,
        "active_faults": 0,
        "cooldown_remaining": 0,
        "pending_remediation": False,
    }


def test_valid_execution(safety, valid_execution):
    assert safety.validate_execution(**valid_execution)


@pytest.mark.parametrize(
    "field,value",
    [
        ("hostname", "phoenixops-control"),
        ("hostname", "phoenixops-web-2"),
        ("hostname", "unknown-host"),
        ("scenario", "unsupported"),
        ("confirmed", False),
        ("target_healthy", False),
        ("reference_healthy", False),
        ("active_faults", 1),
        ("active_faults", -1),
        ("cooldown_remaining", 120),
        ("pending_remediation", True),
    ],
)
def test_unsafe_execution(
    safety,
    valid_execution,
    field,
    value,
):
    valid_execution[field] = value

    with pytest.raises(ChaosSafetyError):
        safety.validate_execution(**valid_execution)