
# PhoenixOps Operational Runbook

## Purpose

This runbook documents routine operations, health checks,
incident investigation and safe infrastructure management.

## 1. Start the Environment

Using the AWS EC2 console:

1. Start the existing control instance.
2. Start both existing web instances.
3. Wait for EC2 status checks to pass.
4. Establish an authorized Systems Manager session.
5. Verify infrastructure health.

Do not launch replacement instances for routine startup.

## 2. Control Node Health

Run on the control node:

```bash
for service in \
    nagios4 \
    puppetserver \
    puppetdb \
    postgresql \
    apache2 \
    amazon-cloudwatch-agent \
    phoenixops-dashboard
do
    printf '%-30s ' "$service"
    systemctl is-active "$service"
done
```

Expected: all services active.

## 3. Managed Web Node Health

From the control node:

```bash
for host in 10.0.1.217 10.0.1.245
do
    if curl -fsS --max-time 5 "http://$host/" | grep -q PhoenixOps
    then
        echo "$host HEALTHY"
    else
        echo "$host UNHEALTHY"
    fi
done
```

## 4. Nagios Configuration Validation

```bash
nagios4 -v /etc/nagios4/nagios.cfg
```

Expected:

- Zero configuration errors.
- Zero configuration warnings.

Validate configuration before reloading Nagios.

```bash
systemctl reload nagios4
```

## 5. Incident Investigation

Inspect recent monitoring events:

```bash
tail -n 50 /var/log/nagios4/nagios.log
```

Inspect structured remediation events:

```bash
tail -n 30 /var/log/phoenixops/incidents.jsonl
```

Inspect event-handler execution:

```bash
tail -n 30 /var/log/phoenixops/event-handler.log
```

Correlate events using incident identifiers and UTC timestamps.

Review:

- Failure detection.
- Failure classification.
- Policy selection.
- Command dispatch.
- Execution completion.
- Recovery verification.
- Escalation.

## 6. Automated Recovery Handling

When a supported HTTP failure occurs, Nagios invokes
the remediation engine after HARD CRITICAL confirmation.

Allow the automated workflow to complete.

Avoid manually triggering Puppet or additional SSM commands
while an existing remediation command is active.

Concurrent intervention can invalidate recovery measurements
or interfere with pending-command state.

## 7. Pending Remediation Investigation

Inspect the remediation state directory:

```bash
ls -la /var/lib/phoenixops
ls -la /var/lib/phoenixops/locks
```

Use the AWS Systems Manager console to investigate
the associated Run Command execution.

Never delete locks or pending state merely to bypass
duplicate-prevention safeguards.

Operator reconciliation is permitted only after reviewing
the associated command state and incident evidence.

## 8. Dashboard Troubleshooting

Check service status:

```bash
systemctl status phoenixops-dashboard --no-pager
```

Check recent service logs:

```bash
journalctl -u phoenixops-dashboard -n 30 --no-pager
```

Check API health:

```bash
curl -fsS http://127.0.0.1:8000/api/health
```

Check the listener:

```bash
ss -ltnp 'sport = :8000'
```

If systemd reports status 200/CHDIR, inspect the application
directory and its parent-directory traversal permissions.

```bash
namei -l /opt/phoenixops/dashboard-app

getfacl /opt/phoenixops
```

The dashboard user requires traversal permission on
/opt/phoenixops without broad read or write permissions.

Use the repository permission configuration script
to restore the intended ACL configuration when appropriate.

## 9. Dashboard Data Troubleshooting

If infrastructure health is unknown:

- Check Nagios service status.
- Check monitoring data freshness.
- Verify dashboard read access to status.dat.

If incident history is unavailable:

- Verify that incidents.jsonl exists.
- Verify dashboard read permissions.

If experiment results are unavailable:

- Verify the historical JSON report exists.
- Verify live report directory permissions.
- Inspect dashboard service logs.

Do not substitute fabricated healthy values for missing data.

## 10. CloudWatch and SNS

Use the AWS console to review:

- PhoenixOps log groups.
- Remediation metrics.
- Recovery duration metrics.
- Escalation alarms.
- Verification failure alarms.
- Frequent remediation alarms.
- SNS topic and subscription status.

A successful SNS publish does not independently confirm
email delivery to the subscriber.

## 11. Controlled Chaos Testing

Only perform fault injection against the designated
development web node.

Safety requirements:

- Confirm both web nodes are healthy before testing.
- Maintain the reference web node.
- Allow only one active fault experiment.
- Confirm no unresolved remediation command exists.
- Respect remediation cooldown.
- Preserve experiment and incident evidence.

Do not perform simultaneous destructive fault injection
against both web nodes.

## 12. Cost Management

- Review AWS Billing and Cost Management.
- Monitor the PhoenixOps monthly budget.
- Stop EC2 instances when the environment is idle.
- Review EBS, S3, CloudWatch and public IPv4 usage.
- Remove temporary resources after confirming they are unused.
- Preserve Terraform state and required persistent storage.

Budget alerts are notifications, not a hard spending limit.

## 13. Safe Shutdown

Before stopping the environment:

1. Confirm no chaos experiment is active.
2. Confirm no remediation command is pending.
3. Save project evidence and required configuration changes.
4. Close dashboard port-forwarding sessions.
5. Exit administrative sessions.
6. Stop the three existing EC2 instances using the AWS console.

Do not terminate instances during routine shutdown.

Persistent storage and other retained AWS resources may
continue generating charges.

## 14. Recovery Acceptance Criteria

An infrastructure recovery is successful when:

- The affected service responds successfully.
- Expected managed content is restored.
- Recovery verification succeeds.
- Incident evidence is recorded.
- Nagios subsequently confirms the healthy state.

A successful SSM command alone is not sufficient proof
of application recovery.
