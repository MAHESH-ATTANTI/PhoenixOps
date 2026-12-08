import platform
import subprocess
import time
from pathlib import Path

from dashboard.config import HOSTS, NAGIOS_STATUS_FILE


MAX_STATUS_AGE = 180

CONTROL_SERVICES = {
    "Nagios": "nagios4",
    "Puppet Server": "puppetserver",
    "PuppetDB": "puppetdb",
    "PostgreSQL": "postgresql",
    "Apache": "apache2",
    "CloudWatch Agent": "amazon-cloudwatch-agent",
}

WEB_CHECKS = (
    "HTTP Availability",
    "HTTP Content Integrity",
)

SERVICE_STATES = {
    "0": "healthy",
    "1": "warning",
    "2": "critical",
    "3": "unknown",
}


def parse_nagios_status(path):
    blocks = []
    current = None

    with Path(path).open(
        "r",
        encoding="utf-8",
        errors="replace",
    ) as file:

        for line in file:
            line = line.strip()

            if line.endswith("{"):
                current = {
                    "type": line[:-1].strip()
                }

            elif line == "}":
                if current is not None:
                    blocks.append(current)

                current = None

            elif current is not None and "=" in line:
                key, value = line.split("=", 1)
                current[key.strip()] = value.strip()

    return blocks


def fresh_timestamp(value):
    try:
        age = time.time() - float(value)

        return 0 <= age <= MAX_STATUS_AGE

    except (TypeError, ValueError):
        return False


def read_nagios_status(path):
    try:
        blocks = parse_nagios_status(path)

        info = next(
            (
                block for block in blocks
                if block["type"] == "info"
            ),
            {},
        )

        if not fresh_timestamp(info.get("created")):
            return None

        return blocks

    except OSError:
        return None


def check_system_service(service):
    if platform.system() != "Linux":
        return "unknown"

    try:
        result = subprocess.run(
            ["systemctl", "is-active", service],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )

        state = result.stdout.strip()

        if state == "active":
            return "healthy"

        if state in {"inactive", "failed"}:
            return "critical"

        if state in {"activating", "deactivating"}:
            return "warning"

        return "unknown"

    except (OSError, subprocess.TimeoutExpired):
        return "unknown"


def aggregate_status(statuses):
    if not statuses:
        return "unknown"

    for state in (
        "critical",
        "warning",
        "unknown",
    ):
        if state in statuses:
            return state

    if all(state == "healthy" for state in statuses):
        return "healthy"

    return "unknown"


def control_health():
    checks = [
        {
            "name": name,
            "status": check_system_service(service),
        }
        for name, service in CONTROL_SERVICES.items()
    ]

    return {
        "status": aggregate_status(
            [check["status"] for check in checks]
        ),
        "checks": checks,
        "source": "systemd",
    }


def web_health(hostname, blocks):
    checks = []

    if blocks is None:
        return {
            "status": "unknown",
            "checks": [],
            "source": "nagios",
        }

    host = next(
        (
            block for block in blocks
            if block["type"] == "hoststatus"
            and block.get("host_name") == hostname
        ),
        {},
    )

    host_status = "unknown"

    if (
        host.get("has_been_checked") == "1"
        and fresh_timestamp(host.get("last_check"))
    ):
        host_status = {
            "0": "healthy",
            "1": "critical",
            "2": "critical",
        }.get(
            host.get("current_state"),
            "unknown",
        )

    checks.append({
        "name": "Host Reachability",
        "status": host_status,
    })

    for service_name in WEB_CHECKS:
        service = next(
            (
                block for block in blocks
                if block["type"] == "servicestatus"
                and block.get("host_name") == hostname
                and block.get("service_description")
                == service_name
            ),
            {},
        )

        status = "unknown"

        if (
            service.get("has_been_checked") == "1"
            and fresh_timestamp(
                service.get("last_check")
            )
        ):
            status = SERVICE_STATES.get(
                service.get("current_state"),
                "unknown",
            )

        checks.append({
            "name": service_name,
            "status": status,
        })

    return {
        "status": aggregate_status(
            [check["status"] for check in checks]
        ),
        "checks": checks,
        "source": "nagios",
    }


def get_infrastructure_health(path=None):
    status_path = (
        NAGIOS_STATUS_FILE if path is None else path
    )

    blocks = read_nagios_status(status_path)

    hosts = []

    for hostname, configuration in HOSTS.items():

        if configuration["role"] == "control":
            health = control_health()
        else:
            health = web_health(hostname, blocks)

        hosts.append({
            "hostname": hostname,
            **configuration,
            **health,
        })

    return hosts