#!/bin/bash

set -u
umask 027

HOST="${1:-}"
STATE="${2:-}"
STATE_TYPE="${3:-}"
SERVICE="${4:-}"

REGION="ap-southeast-2"
DOCUMENT="PhoenixOps-PuppetRemediation"
AWS="/usr/local/bin/aws"

LOG="/var/log/phoenixops/remediation.log"
LOCK_DIR="/var/lib/phoenixops/locks"
COOLDOWN=600

export AWS_PAGER=""
export AWS_MAX_ATTEMPTS=2

log() {
    printf '%s | host=%s | service=%s | %s\n' \
        "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" \
        "$HOST" "$SERVICE" "$*" >> "$LOG"
}

# Ignore non-critical and unconfirmed failures
if [[ "$STATE" != "CRITICAL" || "$STATE_TYPE" != "HARD" ]]; then
    exit 0
fi

# Allow only supported services
case "$SERVICE" in
    "HTTP Availability"|"HTTP Content Integrity")
        ;;
    *)
        exit 1
        ;;
esac

# Map authorized hosts to EC2 instances
case "$HOST" in
    phoenixops-web-1)
        INSTANCE_ID="i-0d1f2cd54c18ba63e"
        ;;
    phoenixops-web-2)
        INSTANCE_ID="i-0c55f265975a109d7"
        ;;
    *)
        exit 1
        ;;
esac

LOCK_FILE="$LOCK_DIR/$HOST.lock"
LAST_RUN="$LOCK_DIR/$HOST.last"

# Prevent simultaneous remediation of the same host
exec 9>"$LOCK_FILE" || exit 1

if ! flock -n 9; then
    log "SKIPPED: Remediation already running"
    exit 0
fi

# Prevent repeated remediation within cooldown period
NOW=$(date +%s)

if [[ -f "$LAST_RUN" ]]; then
    read -r PREVIOUS < "$LAST_RUN"

    if [[ "$PREVIOUS" =~ ^[0-9]+$ ]] &&
       (( NOW - PREVIOUS < COOLDOWN )); then
        log "SKIPPED: Cooldown active"
        exit 0
    fi
fi

printf '%s\n' "$NOW" > "$LAST_RUN" || exit 1

log "STARTED: HARD CRITICAL detected"

# Dispatch approved SSM remediation document
if ! COMMAND_ID=$("$AWS" ssm send-command \
    --region "$REGION" \
    --document-name "$DOCUMENT" \
    --instance-ids "$INSTANCE_ID" \
    --timeout-seconds 60 \
    --comment "PhoenixOps automated remediation" \
    --query 'Command.CommandId' \
    --output text \
    --cli-connect-timeout 5 \
    --cli-read-timeout 10 2>&1); then

    log "FAILED: SSM dispatch error: $COMMAND_ID"
    exit 1
fi

log "DISPATCHED: command_id=$COMMAND_ID"

# Wait for the remote execution result
if "$AWS" ssm wait command-executed \
    --region "$REGION" \
    --command-id "$COMMAND_ID" \
    --instance-id "$INSTANCE_ID" \
    --cli-connect-timeout 5 \
    --cli-read-timeout 10 >> "$LOG" 2>&1; then

    log "EXECUTION_SUCCESS: command_id=$COMMAND_ID"

    # Map hosts to private IP addresses
    case "$HOST" in
        phoenixops-web-1)
            ADDRESS="10.0.1.217"
            ;;
        phoenixops-web-2)
            ADDRESS="10.0.1.245"
            ;;
    esac

    # Verify HTTP availability and content integrity
    for ATTEMPT in 1 2 3; do

        if /usr/lib/nagios/plugins/check_http \
            -H "$ADDRESS" -p 80 -u / -t 5 \
            >> "$LOG" 2>&1 && \
           /usr/lib/nagios/plugins/check_http \
            -H "$ADDRESS" -p 80 -u / \
            -s "PhoenixOps" -t 5 \
            >> "$LOG" 2>&1; then

            log "RECOVERY_VERIFIED: command_id=$COMMAND_ID attempt=$ATTEMPT"
            exit 0
        fi

        log "VERIFICATION_RETRY: attempt=$ATTEMPT"

        if [[ "$ATTEMPT" -lt 3 ]]; then
            sleep 5
        fi
    done

    log "RECOVERY_FAILED: command_id=$COMMAND_ID"
    exit 1

else
    log "UNCONFIRMED: Check SSM result for command_id=$COMMAND_ID"
    exit 1
fi