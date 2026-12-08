import os
from pathlib import Path

PROJECT_NAME = "PhoenixOps"
ENVIRONMENT = "dev"
REGION = "ap-southeast-2"
VERSION = "1.0.0"

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

INCIDENT_LOG = Path(
    os.getenv(
        "PHOENIXOPS_INCIDENT_LOG",
        "/var/log/phoenixops/incidents.jsonl",
    )
)

NAGIOS_STATUS_FILE = Path(
    os.getenv(
        "PHOENIXOPS_NAGIOS_STATUS",
        "/var/lib/nagios4/status.dat",
    )
)

CHAOS_RESULTS_DIR = Path(
    os.getenv(
        "PHOENIXOPS_CHAOS_RESULTS",
        "/var/lib/phoenixops/chaos/results",
    )
)

HOSTS = {
    "phoenixops-control": {
        "role": "control",
        "private_ip": "10.0.1.167",
        "services": [
            "Nagios",
            "Puppet Server",
            "PuppetDB",
            "PostgreSQL",
            "Apache",
            "CloudWatch Agent",
        ],
    },
    "phoenixops-web-1": {
        "role": "web",
        "private_ip": "10.0.1.217",
        "services": [
            "Nginx",
            "Puppet Agent",
            "SSM Agent",
        ],
    },
    "phoenixops-web-2": {
        "role": "web",
        "private_ip": "10.0.1.245",
        "services": [
            "Nginx",
            "Puppet Agent",
            "SSM Agent",
        ],
    },
}