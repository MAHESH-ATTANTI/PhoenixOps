#!/usr/bin/env bash

set -eu

umask 027

export AWS_DEFAULT_REGION="ap-southeast-2"
export AWS_PAGER=""
export AWS_MAX_ATTEMPTS=1
export PYTHONUNBUFFERED=1
export PYTHONDONTWRITEBYTECODE=1
export AWS_METADATA_SERVICE_TIMEOUT=2
export AWS_METADATA_SERVICE_NUM_ATTEMPTS=1

if [ "$#" -ne 4 ]; then
    echo "Invalid PhoenixOps event arguments" >&2
    exit 2
fi

HOST="$1"
STATE="$2"
STATE_TYPE="$3"
SERVICE="$4"

if [ "$STATE" != "CRITICAL" ] ||
   [ "$STATE_TYPE" != "HARD" ]; then
    exit 0
fi

case "$HOST" in
    phoenixops-web-1|phoenixops-web-2)
        ;;
    *)
        exit 0
        ;;
esac

LOG="/var/log/phoenixops/event-handler.log"

exec >> "$LOG" 2>&1

printf '[%s] START host=%s service=%s state=%s type=%s\n' \
    "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
    "$HOST" "$SERVICE" "$STATE" "$STATE_TYPE"

cd /opt/phoenixops/python

RC=0

/usr/bin/timeout \
    --signal=TERM \
    --kill-after=5s \
    270s \
    /opt/phoenixops/python/.venv/bin/python \
    -B -m automation.remediation.cli \
    --host "$HOST" \
    --service "$SERVICE" \
    --state "$STATE" \
    --state-type "$STATE_TYPE" \
    --execute || RC=$?

printf '[%s] END host=%s exit_code=%s\n' \
    "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
    "$HOST" "$RC"

exit "$RC"