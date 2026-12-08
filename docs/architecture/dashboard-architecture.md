
# PhoenixOps — Dashboard Architecture

## Overview

The PhoenixOps dashboard provides a read-only operational interface
for infrastructure health, incident history, automated remediation
and measured recovery performance.

The application runs on the AWS control node using FastAPI,
Uvicorn and a dedicated systemd service.

## Application Architecture

```mermaid
flowchart TB
    subgraph CLIENT["Authorized Local Client"]
        BROWSER["Web Browser"]
        LOCAL["localhost:8001"]
        BROWSER --> LOCAL
    end

    LOCAL --> TUNNEL["AWS SSM Port Forwarding"]

    subgraph CONTROL["PhoenixOps Control Node"]
        SSM["SSM Agent"]
        SYSTEMD["phoenixops-dashboard.service"]
        UV["Uvicorn - 127.0.0.1:8000"]
        API["FastAPI Application"]

        SYSTEMD --> UV
        SSM --> UV
        UV --> API

        subgraph FRONTEND["Frontend"]
            HTML["HTML"]
            CSS["CSS"]
            JS["JavaScript"]
            HTML --- CSS
            HTML --- JS
        end

        subgraph SERVICES["Backend Services"]
            HEALTH["Infrastructure Health"]
            INCIDENTS["Incident History"]
            METRICS["Recovery Analytics"]
        end

        API --> FRONTEND
        API --> HEALTH
        API --> INCIDENTS
        API --> METRICS

        subgraph SOURCES["Read-only Data Sources"]
            SYS["Systemd Service Status"]
            NAGIOS["Nagios status.dat"]
            LOG["Structured Incident Log"]
            LIVE["Live Chaos Experiment Reports"]
            HIST["Historical Experiment Results"]
        end

        HEALTH --> SYS
        HEALTH --> NAGIOS
        INCIDENTS --> LOG
        METRICS --> LIVE
        METRICS --> HIST
    end

    TUNNEL --> SSM
```

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python and FastAPI |
| Application server | Uvicorn |
| Frontend | HTML, CSS, JavaScript |
| Service management | systemd |
| Remote access | AWS SSM port forwarding |
| File permissions | Linux ACL |
| Automated testing | pytest |
| Monitoring data | Nagios and systemd |
| Incident data | JSON Lines |
| Experiment data | JSON |

## Application Structure

```text
dashboard/
├── __init__.py
├── config.py
├── main.py
├── services/
│   ├── __init__.py
│   ├── health.py
│   ├── incidents.py
│   └── metrics.py
└── static/
    ├── index.html
    ├── style.css
    ├── app.js
    └── analytics.js
```

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | / | Dashboard interface |
| GET | /api/info | Application information |
| GET | /api/health | Dashboard API health |
| GET | /api/infrastructure | Managed infrastructure health |
| GET | /api/incidents | Structured incident history |
| GET | /api/analytics | Experiment results and recovery metrics |

## Data Sources

| Source | Location |
|---|---|
| Control services | systemctl is-active |
| Nagios monitoring | /var/lib/nagios4/status.dat |
| Incident history | /var/log/phoenixops/incidents.jsonl |
| Live experiment reports | /var/lib/phoenixops/chaos/results/ |
| Historical results | docs/test-results/phase-13/experiment-results.json |

## Infrastructure Health

The dashboard evaluates six control-node services:

- Nagios
- Puppet Server
- PuppetDB
- PostgreSQL
- Apache
- CloudWatch Agent

Web-node health is obtained from Nagios:

- Host reachability.
- HTTP availability.
- HTTP content integrity.

Missing, stale or unavailable monitoring data is represented
as unknown rather than incorrectly reported as healthy.

## Recovery Analytics

Historical and live experiment reports are combined using unique
experiment identifiers to prevent duplicate counting.

Live reports take precedence when matching experiment identifiers
exist in both sources.

The dashboard calculates:

- Total experiments.
- Successful and failed experiments.
- Observed recovery success rate.
- Mean Time to Detect.
- Mean Time to Recover.
- Mean remediation duration.
- Unique failure scenarios.
- Automatic and reconstructed report counts.

## Incident History

Structured JSON Lines events are grouped by incident identifier.

The interface displays incident status, affected host, service,
timestamp and expandable event timelines.

The incident reader uses bounded file reads and a limited number
of recent incidents.

## Frontend Features

- Operational overview.
- Infrastructure health cards.
- Interactive architecture inventory.
- Managed infrastructure table.
- Recovery duration visualization.
- Remediation pipeline visualization.
- Expandable incident timelines.
- Chaos experiment results.
- Manual refresh.
- Configured 15-second automatic refresh.

## Deployment Configuration

| Setting | Value |
|---|---|
| Application directory | /opt/phoenixops/dashboard-app |
| Service | phoenixops-dashboard.service |
| Service user | phoenixops-dashboard |
| Service group | phoenixops-dashboard |
| Listening address | 127.0.0.1 |
| Application port | 8000 |
| Local forwarded port | 8001 |
| Restart policy | on-failure |

## Security Controls

- Dedicated non-root service account.
- Loopback-only application listener.
- Authorized SSM port forwarding.
- Read-only monitoring data access.
- Root-owned application directory.
- NoNewPrivileges enabled.
- ProtectSystem=strict.
- ProtectHome enabled.
- PrivateTmp enabled.
- Empty capability bounding set.
- Configured loopback-only systemd network restrictions.
- Browser security headers.
- No dashboard remediation execution endpoints.

The dashboard does not require AWS API credentials.

## Deployment Validation

| Validation | Observed Result |
|---|---|
| Local dashboard tests | 38 passed |
| Production dashboard tests | 38 passed |
| Systemd service | Active |
| API health | Healthy |
| Healthy infrastructure nodes | 3 of 3 |
| Read-only permission checks | Passed |
| Observed recovery rate | 100 percent across 5 experiments |
| Live incident history | Available |
| Public dashboard listener | None |

## Known Limitations

- The dashboard is hosted on a single control node.
- Access requires an authorized SSM session.
- Infrastructure health depends on available monitoring data.
- Recovery metrics represent a limited experimental sample.
- Two historical experiment reports were reconstructed.
- Effective systemd network isolation has not been independently
  penetration-tested.
- Automatic refresh and interactive controls require final
  acceptance testing.

The dashboard is an observability interface, not a remediation
control plane.
```
