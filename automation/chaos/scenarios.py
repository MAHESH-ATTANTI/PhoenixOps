from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class FaultScenario:
    name: str
    description: str
    commands: Tuple[str, ...]
    expected_failure: str
    recovery_commands: Tuple[str, ...]


SCENARIOS = {
    "nginx_stop": FaultScenario(
        name="nginx_stop",
        description="Stop the Nginx service",
        commands=(
            "systemctl stop nginx",
        ),
        expected_failure="http_availability",
        recovery_commands=(
            "systemctl start nginx",
        ),
    ),

    "nginx_package_removal": FaultScenario(
        name="nginx_package_removal",
        description="Remove the managed Nginx package",
        commands=(
            "apt-get remove -y nginx nginx-core",
        ),
        expected_failure="http_availability",
        recovery_commands=(
            "/opt/puppetlabs/bin/puppet agent --test",
        ),
    ),

    "website_file_deletion": FaultScenario(
        name="website_file_deletion",
        description="Delete the Puppet-managed website file",
        commands=(
            "rm -f /var/www/html/index.nginx-debian.html",
        ),
        expected_failure="http_availability",
        recovery_commands=(
            "/opt/puppetlabs/bin/puppet agent --test",
        ),
    ),

    "website_content_drift": FaultScenario(
        name="website_content_drift",
        description="Modify the Puppet-managed website content",
        commands=(
            "printf 'Controlled content drift test\\n' > "
            "/var/www/html/index.nginx-debian.html",
        ),
        expected_failure="http_content_drift",
        recovery_commands=(
            "/opt/puppetlabs/bin/puppet agent --test",
        ),
    ),
}


def get_scenario(name: str) -> FaultScenario:
    if name not in SCENARIOS:
        raise ValueError(f"Unsupported fault scenario: {name}")

    return SCENARIOS[name]


def list_scenarios():
    return list(SCENARIOS.keys())