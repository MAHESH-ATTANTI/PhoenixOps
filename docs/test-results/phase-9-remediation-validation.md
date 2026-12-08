# Phase 9 — Automated Remediation Validation

## 1. Objective

Implement and validate an automated self-healing pipeline that detects web infrastructure failures, executes corrective actions through AWS Systems Manager and Puppet, and verifies service recovery.

## 2. Implementation Components

- Nagios event handlers
- Bash remediation script
- AWS Systems Manager Run Command
- Custom SSM remediation document
- Restricted IAM remediation permissions
- Puppet configuration management
- Host-level remediation locking
- Cooldown enforcement
- HTTP availability and content verification
- Timestamped remediation logging

## 3. Remediation Workflow

Nagios Detection → HARD CRITICAL Confirmation → Host Lock → Cooldown Check → SSM Run Command → Puppet Remediation → HTTP Verification → Recovery Logging → Nagios Recovery Confirmation

## 4. Configuration

| Parameter | Value |
|---|---|
| AWS Region | ap-southeast-2 |
| Monitoring interval | 60 seconds |
| Retry interval | 60 seconds |
| Maximum check attempts | 3 |
| Remediation trigger | HARD CRITICAL |
| Cooldown duration | 600 seconds |
| Maximum verification attempts | 3 |
| Verification retry interval | 5 seconds |
| HTTP verification timeout | 5 seconds |
| SSM document | PhoenixOps-PuppetRemediation |
| Event handler timeout | 300 seconds |

## 5. Functional Test Results

| Test scenario | Expected result | Status |
|---|---|---|
| Nginx service stopped | Automated service restart | PASS |
| Managed webpage deleted | Automated file recreation | PASS — operator confirmed |
| Unauthorized webpage modification | Original content restored | PASS |
| Concurrent remediation requests | Duplicate execution prevented | PASS |
| HTTP availability verification | HTTP 200 response | PASS |
| HTTP content verification | Expected content marker detected | PASS |
| Cooldown enforcement | Repeated remediation skipped | PASS |
| Independent monitoring verification | Nagios returns to OK | PASS |

## 6. Nginx Service Recovery

Target: phoenixops-web-1

Test date: 2026-12-01

All timestamps are UTC.

| Event | Timestamp |
|---|---|
| First SOFT CRITICAL | 12:25:18 |
| Second SOFT CRITICAL | 12:26:18 |
| HARD CRITICAL | 12:27:18 |
| SSM command dispatched | 12:27:19 |
| SSM execution confirmed | 12:27:25 |
| Nagios recovery confirmed | 12:28:18 |

### Recorded Metrics

- Failure confirmation duration: 120 seconds
- SSM dispatch delay: 1 second
- SSM execution confirmation duration: 6 seconds
- HARD CRITICAL to execution confirmation: 7 seconds
- HARD CRITICAL to Nagios recovery confirmation: 60 seconds
- First detection to Nagios recovery confirmation: 180 seconds

Result: PASS

## 7. Managed Webpage Recreation

Target: phoenixops-web-2

Fault: Deletion of the Puppet-managed webpage.

Managed file:

`/var/www/html/index.nginx-debian.html`

Expected behavior:

- HTTP availability check reports a failure or warning.
- HTTP content integrity check reports CRITICAL.
- Nagios triggers automated remediation after HARD CRITICAL confirmation.
- Puppet recreates the missing webpage.
- Monitoring returns to its healthy state.

Result: PASS based on operator confirmation.

Detailed timing and raw checksum evidence were not retained in the validation record.

## 8. Unauthorized Content Drift Recovery

Target: phoenixops-web-1

Test date: 2026-12-01

All timestamps are UTC.

| Event | Timestamp |
|---|---|
| First SOFT CRITICAL | 15:38:20 |
| Second SOFT CRITICAL | 15:39:20 |
| HARD CRITICAL | 15:40:20 |
| Remediation started | 15:40:20 |
| SSM command dispatched | 15:40:21 |
| SSM execution confirmed | 15:40:37 |
| Immediate recovery verified | 15:40:37 |
| Nagios recovery confirmed | 15:41:20 |

### Recorded Metrics

| Metric | Observed value |
|---|---|
| Failure confirmation duration | 120 seconds |
| SSM dispatch delay | 1 second |
| SSM execution confirmation duration | 16 seconds |
| HARD CRITICAL to verified recovery | 17 seconds |
| First detection to verified recovery | 137 seconds |
| First detection to Nagios recovery | 180 seconds |
| Verification attempts required | 1 |
| Restored HTTP status | 200 OK |
| HTTP response time | Approximately 1 ms |

Result: PASS

## 9. Duplicate Remediation Prevention

During the Nginx service failure test, multiple monitoring services detected the same underlying failure.

The host-level lock prevented simultaneous remediation execution.

Observed log:

`SKIPPED: Remediation already running`

Result: PASS

## 10. Cooldown Enforcement

A simulated HARD CRITICAL event was submitted after successful content drift recovery.

Observed timestamp: 2026-12-01T15:44:01Z

Observed log:

`SKIPPED: Cooldown active`

Elapsed time since remediation started: 221 seconds.

Configured cooldown: 600 seconds.

The repeated remediation request was rejected by the cooldown guard.

Result: PASS

## 11. Recovery Verification

Following successful SSM execution, the event handler performs:

- HTTP availability verification.
- HTTP content marker verification.
- Up to three verification attempts.
- Timestamped recovery success or failure logging.

Observed log:

`RECOVERY_VERIFIED: command_id=da3c08aa-6a2f-4503-ba17-8c73922853e2 attempt=1`

Result: PASS

## 12. Security Controls

- Remediation execution through AWS Systems Manager.
- No inbound SSH requirement.
- Restricted SSM document and target instance permissions.
- EC2 IAM role-based authentication.
- Supported host and service allowlisting.
- Restricted remediation script and log directory permissions.
- No static AWS credentials required.

## 13. Runtime Paths

| Component | Path |
|---|---|
| Remediation script | /opt/phoenixops/remediation/remediate.sh |
| Remediation log | /var/log/phoenixops/remediation.log |
| Host locks and cooldown state | /var/lib/phoenixops/locks/ |
| Nagios log | /var/log/nagios4/nagios.log |
| Managed webpage | /var/www/html/index.nginx-debian.html |

## 14. Known Limitations

- Host-to-instance and private IP mappings are static.
- Cooldown state is recorded before SSM dispatch.
- Failed remediation does not yet have an automatic retry and escalation pipeline.
- SSM waiter expiration may leave the remote execution result unconfirmed.
- Content verification checks an expected marker rather than the complete file checksum.
- Exact fault injection timestamps are unavailable for the recorded automated recovery tests.
- Full fault-to-recovery MTTR and MTTD cannot be calculated from the available evidence.
- Recorded durations represent individual experiments rather than statistical averages.
- Structured incident records and centralized alerting are planned for subsequent phases.

## 15. Conclusion

PhoenixOps successfully demonstrated an event-driven self-healing infrastructure integrating Nagios, AWS Systems Manager and Puppet.

Automated service recovery, webpage recreation, content drift remediation, duplicate prevention, cooldown enforcement and immediate recovery verification were validated.

The observed content drift experiment achieved verified recovery within 17 seconds of HARD CRITICAL confirmation.

Phase 9 establishes the foundation for the Python-based remediation engine, centralized observability and automated resilience testing in subsequent phases.