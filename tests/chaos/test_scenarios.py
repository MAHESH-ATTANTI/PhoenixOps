import pytest

from automation.chaos.scenarios import (
    get_scenario,
    list_scenarios,
)


def test_scenario_count():
    assert len(list_scenarios()) == 4


@pytest.mark.parametrize(
    "name",
    [
        "nginx_stop",
        "nginx_package_removal",
        "website_file_deletion",
        "website_content_drift",
    ],
)
def test_valid_scenarios(name):
    scenario = get_scenario(name)

    assert scenario.name == name
    assert scenario.commands
    assert scenario.recovery_commands


def test_invalid_scenario():
    with pytest.raises(ValueError):
        get_scenario("unsupported_fault")


def test_nginx_stop():
    scenario = get_scenario("nginx_stop")

    assert scenario.expected_failure == "http_availability"
    assert scenario.commands == ("systemctl stop nginx",)


def test_content_drift():
    scenario = get_scenario("website_content_drift")

    assert scenario.expected_failure == "http_content_drift"