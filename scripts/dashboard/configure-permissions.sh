#!/usr/bin/env bash

set -euo pipefail

DASHBOARD_USER="phoenixops-dashboard"

if [[ "$(id -u)" -ne 0 ]]; then
    echo "Run this script as root."
    exit 1
fi

command -v setfacl >/dev/null || {
    echo "Install the acl package first."
    exit 1
}

id "$DASHBOARD_USER" >/dev/null 2>&1 || \
    useradd \
        --system \
        --user-group \
        --no-create-home \
        --shell /usr/sbin/nologin \
        "$DASHBOARD_USER"

setfacl -m "u:${DASHBOARD_USER}:--x" \
    /opt/phoenixops \
    /var/lib/nagios4 \
    /var/log/phoenixops \
    /var/lib/phoenixops \
    /var/lib/phoenixops/chaos

setfacl -m "u:${DASHBOARD_USER}:r--" \
    /var/lib/nagios4/status.dat \
    /var/log/phoenixops/incidents.jsonl

setfacl -m "u:${DASHBOARD_USER}:r-x" \
    /var/lib/phoenixops/chaos/results

find /var/lib/phoenixops/chaos/results \
    -maxdepth 1 \
    -type f \
    -name '*.json' \
    -exec setfacl -m "u:${DASHBOARD_USER}:r--" {} +

setfacl -d -m "u:${DASHBOARD_USER}:r--" \
    /var/lib/phoenixops/chaos/results

echo "Dashboard permissions configured."