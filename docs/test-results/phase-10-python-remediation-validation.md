
# Phase 10 — Python Remediation Engine Validation

## 1. Objective

Replace the Bash-based remediation handler with a modular Python
remediation engine integrated with Nagios, AWS Systems Manager,
Puppet and HTTP recovery verification.

## 2. Implementation

The Python remediation engine includes:

- Centralized JSON configuration
- Dynamic EC2 instance discovery using Boto3
- Failure classification
- Policy-based remediation decisions
- Retry management with exponential backoff
- Per-host execution locking
- Duplicate remediation prevention
- Persistent remediation state
- 600-second remediation cooldown
- Structured JSON incident logging
- HTTP availability and content verification
- Escalation management
- Pending command reconciliation
- Dry-run and live execution modes
- Nagios event handler integration

## 3. Execution Pipeline

Nagios HARD CRITICAL event
-> Python remediation handler
-> Failure classification
-> Policy evaluation
-> Host locking and cooldown validation
-> Dynamic EC2 target discovery
-> AWS SSM Run Command
-> Puppet desired-state enforcement
-> HTTP recovery verification
-> Persistent state update and incident logging
-> Nagios recovery confirmation

## 4. Infrastructure

Region: ap-southeast-2

| Component | Role |
|---|---|
| phoenixops-control | Monitoring and remediation orchestration |
| phoenixops-web-1 | Managed Nginx web server |
| phoenixops-web-2 | Managed Nginx web server |

SSM Document: PhoenixOps-PuppetRemediation

## 5. Automated Unit Testing

Test date: December 2, 2026

Command:

    python -m pytest tests/unit/ -q

Final local result:

    153 passed in 3.99s

The test suite covers configuration, discovery, classification,
policy evaluation, retry management, state management, logging,
verification, escalation, AWS integration mocks, reconciliation
and CLI execution.

## 6. Live Test 1 — Nginx Service Failure

Target: phoenixops-web-1

Date: December 2, 2026

Failure injection: Nginx service stopped manually.

| Event | Time (UTC) |
|---|---|
| First Nagios detection | 11:22:46 |
| HARD CRITICAL confirmation | 11:24:46 |
| Python failure detection | 11:24:46.460 |
| SSM command dispatched | 11:24:46.804 |
| SSM execution completed | 11:25:01.975 |
| Python recovery verified | 11:25:01.980 |
| Nagios recovery confirmed | 11:25:46 |

### Results

- Python recovery duration: 15.52 seconds
- SSM execution duration: 15.17 seconds
- Remediation attempts: 1
- HTTP verification attempts: 1
- Final HTTP status: 200
- Duplicate remediation blocked by host locking
- Persistent remediation status: success
- Final Nagios status: 11/11 services healthy

Result: PASS

## 7. Live Test 2 — Webpage Content Drift

Target: phoenixops-web-2

Date: December 2, 2026

Failure injection: Puppet-managed webpage replaced with unauthorized
content while Nginx remained operational.

| Event | Time (UTC) |
|---|---|
| Content drift injected | 16:06:54 |
| First Nagios detection | 16:07:41 |
| HARD CRITICAL confirmation | 16:09:41 |
| Python failure detection | 16:09:42.732 |
| SSM command dispatched | 16:09:43.132 |
| SSM execution completed | 16:09:58.290 |
| Python recovery verified | 16:09:58.294 |
| Nagios recovery confirmed | 16:10:41 |

### Results

- Fault-to-first-detection duration: approximately 47 seconds
- Python recovery duration: 15.56 seconds
- SSM execution duration: 15.16 seconds
- Fault-to-Python-verification duration: approximately 184.29 seconds
- Fault-to-Nagios-recovery duration: approximately 227 seconds
- Remediation attempts: 1
- HTTP verification attempts: 1
- Final HTTP status: 200
- Original webpage SHA256 checksum restored
- Original webpage verified using byte-for-byte comparison
- Persistent remediation status: success
- Final Nagios status: 11/11 services healthy

Result: PASS

## 8. Live Cooldown Enforcement

Target: phoenixops-web-2

A synthetic HARD CRITICAL event was submitted after successful
content drift recovery, without injecting another actual failure.

| Parameter | Result |
|---|---|
| Configured cooldown | 600 seconds |
| Remaining cooldown | 376 seconds |
| Execution status | SKIPPED |
| Remediation attempts | 0 |
| Persistent state checksum | Unchanged |
| Persistent state status | success |

The engine logged REMEDIATION_SKIPPED with the reason
"Cooldown active: 376s remaining".

Result: PASS

## 9. Recovery Performance Summary

| Scenario | Python recovery | SSM execution | Attempts | Result |
|---|---:|---:|---:|---|
| Nginx stoppage | 15.52s | 15.17s | 1 | PASS |
| Content drift | 15.56s | 15.16s | 1 | PASS |

Average Python recovery duration: 15.54 seconds

Observed recovery success rate: 100% (2/2 live recovery tests)

Both managed web servers successfully completed automated
remediation through the Python engine.

Python recovery duration measures engine detection to HTTP
verification, not the complete fault-to-recovery interval.

## 10. Validation Coverage

| Feature | Validation |
|---|---|
| Dynamic EC2 discovery | Live verified |
| Failure classification | Live verified |
| Policy evaluation | Live verified |
| Host locking | Live verified |
| Duplicate prevention | Live verified |
| Persistent state | Live verified |
| Cooldown enforcement | Live verified |
| Structured incident logging | Live verified |
| AWS SSM remediation | Live verified |
| HTTP recovery verification | Live verified |
| Retry and exponential backoff | Unit tested |
| Escalation management | Unit tested |
| Pending command reconciliation | Unit tested; no-pending path verified live |
| Nginx service recovery | Live verified |
| Content drift recovery | Live verified |

## 11. Security Controls

- EC2 instance role authentication on the control server
- Restricted SSM remediation document and target permissions
- Region-restricted EC2 discovery permissions
- Authorized hostname allowlist
- HARD CRITICAL event filtering
- Root-owned remediation application and configuration
- Restricted Nagios write access to application files
- Separate writable incident log and state directories
- Host locking and cooldown protection
- Conservative handling of unconfirmed remote executions
- Linux-only live execution and reconciliation

## 12. Known Limitations

- Live retry failure scenarios have not been exercised.
- Live escalation delivery has not been exercised.
- SNS notifications remain disabled until Phase 11.
- Exact fault injection time was not captured for the first test.
- Recovery performance is based on two successful live tests.
- HTTP content verification checks the expected content marker,
  rather than validating the complete webpage checksum.
- Broader failure scenarios and comparative benchmarking are
  reserved for Phase 13.

## 13. Conclusion

The Python remediation engine successfully replaced the Bash-based
Nagios remediation handler.

Automated Nginx recovery, webpage content restoration, duplicate
execution prevention, persistent state and cooldown enforcement
were successfully demonstrated on AWS infrastructure.

Phase 10 implementation and validation: PASS.
