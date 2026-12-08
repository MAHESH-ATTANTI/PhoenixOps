
# Phase 15 - PhoenixOps Dashboard Validation

## Validation Date

December 5, 2026

## Objective

Deploy and validate a read-only operational dashboard
on the existing PhoenixOps AWS control node.

## Implemented Components

- FastAPI backend.
- Uvicorn application server.
- HTML, CSS and JavaScript frontend.
- Infrastructure health service.
- Incident history service.
- Recovery analytics service.
- Dedicated systemd service.
- Read-only Linux ACL configuration.
- Secure AWS SSM port forwarding.

## Dependency Versions

| Dependency | Version |
|---|---|
| FastAPI | 0.162.5 |
| Uvicorn | 0.54.0 |
| Starlette | 1.7.0 |
| pytest | 8.3.5 |
| HTTPX | 0.29.0 |

## Automated Test Results

| Environment | Result |
|---|---|
| Local dashboard tests | 38 passed |
| AWS dashboard tests | 38 passed |
| Combined local regression suite | 314 passed, 1 skipped |
| Dependency compatibility | Passed |

A Starlette TestClient deprecation warning was observed.
It did not cause test failures.

## Live Infrastructure Validation

| Host | Private IP | Observed Status |
|---|---|---|
| phoenixops-control | 10.0.1.167 | Healthy |
| phoenixops-web-1 | 10.0.1.217 | Healthy |
| phoenixops-web-2 | 10.0.1.245 | Healthy |

All six monitored control-node services displayed healthy.

Both web nodes displayed healthy host reachability,
HTTP availability and HTTP content integrity.

## Recovery Analytics Validation

| Metric | Observed Result |
|---|---:|
| Experiments | 5 |
| Successful recoveries | 5 |
| Failed experiments | 0 |
| Observed recovery rate | 100 percent |
| MTTD | 26.531 s |
| MTTR | 158.713 s |
| Mean remediation duration | 11.147 s |
| Unique scenarios | 4 |
| Automatic reports | 3 |
| Reconstructed reports | 2 |

Five experiments appeared without duplicate counting.

## Incident History Validation

The live dashboard displayed structured incident entries
with recovered, skipped and escalated statuses.

Expandable timeline controls were present.

The incident history included successful remediation,
duplicate-prevention events and a simulated CPU escalation.

## Deployment Security Validation

| Control | Observed Result |
|---|---|
| Dedicated non-root service user | Passed |
| Application directory write restriction | Passed |
| Monitoring data read access | Passed |
| Monitoring data write restriction | Passed |
| Systemd service | Active |
| API health | Healthy |
| Loopback-only listener | Verified |
| NoNewPrivileges | Enabled |
| ProtectSystem | Strict |
| ProtectHome | Enabled |
| Configured IPAddressDeny | All addresses |
| Configured IPAddressAllow | Loopback |
| Restart count after correction | 0 |
| SSM dashboard access | Successful |

Effective network isolation was not independently tested.

## Deployment Issue and Resolution

Initial service activation failed with systemd status
200/CHDIR because the dashboard user could not traverse
the /opt/phoenixops parent directory.

Resolution:

```bash
setfacl -m u:phoenixops-dashboard:--x /opt/phoenixops
```

The service subsequently started successfully.

The application remained root-owned and the dashboard
user retained restricted read-only permissions.

## CI/CD Validation

| Workflow | Result |
|---|---|
| Python CI run 4 | Passed |
| Configuration CI run 5 | Passed |
| Deployment Package run 2 | Passed |

Dashboard implementation commit:

    261b1e7

Architecture documentation commit:

    dc9912c

The updated deployment workflow generates separate
remediation and dashboard archives with checksum verification.

## Remaining Acceptance Checks

- Manual and automatic dashboard refresh behavior.
- Interactive architecture and incident timeline controls.
- Final API data-source validation.
- Final infrastructure smoke testing.
- Screenshot evidence review.

## Conclusion

The dashboard was successfully deployed on AWS and
displayed live infrastructure health, recovery analytics
and structured incident history.

Production deployment and automated dashboard testing
passed. Final project acceptance is tracked separately.
