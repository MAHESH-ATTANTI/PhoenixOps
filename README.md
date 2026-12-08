
# PhoenixOps

### Self-Healing Web Infrastructure with Automated Remediation Pipeline

![AWS](https://img.shields.io/badge/AWS-Cloud-FF9900)
![Terraform](https://img.shields.io/badge/Terraform-IaC-844FBA)
![Puppet](https://img.shields.io/badge/Puppet-Configuration-FE5000)
![Nagios](https://img.shields.io/badge/Nagios-Monitoring-000000)
![Python](https://img.shields.io/badge/Python-Automation-3776AB)
![FastAPI](https://img.shields.io/badge/FastAPI-Dashboard-009688)
![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-CI%2FCD-2088FF)
![Linux](https://img.shields.io/badge/Linux-Ubuntu-E95420)
![Python CI](https://github.com/Hemanth870-tech/PhoenixOps/actions/workflows/python-ci.yml/badge.svg)
![Configuration CI](https://github.com/Hemanth870-tech/PhoenixOps/actions/workflows/configuration-ci.yml/badge.svg)

## Project Overview

PhoenixOps is an AWS-hosted self-healing infrastructure project
that integrates Infrastructure as Code, configuration management,
continuous monitoring, event-driven automation and recovery
verification into a closed-loop remediation system.

The platform automatically detects supported web infrastructure
failures, evaluates remediation policies, restores the desired
configuration and verifies service recovery without requiring
manual intervention during the recovery process.

A live operational dashboard provides infrastructure health,
incident timelines and measured recovery performance.

## Project Highlights

| Metric | Observed Result |
|---|---:|
| Managed EC2 instances | 3 |
| Monitored Nagios services | 11 |
| Successful chaos experiments | 5/5 |
| Observed recovery success rate | 100% |
| Mean Time to Detect (MTTD) | 26.531 s |
| Mean Time to Recover (MTTR) | 158.713 s |
| Mean remediation duration | 11.147 s |
| Local automated tests passed | 314 |
| Production dashboard tests passed | 38 |
| Validated failure scenarios | 4 |

Results represent controlled development-environment experiments
rather than guaranteed production reliability.

## Problem Statement

Traditional infrastructure operations rely heavily on manual
failure detection, troubleshooting and recovery.

Monitoring tools identify failures, while configuration management
tools enforce desired state. Without an integrated feedback loop,
these capabilities remain disconnected and increase operational
overhead and recovery time.

PhoenixOps addresses this automation gap by connecting monitoring,
policy-based remediation, configuration enforcement and recovery
verification into a unified event-driven workflow.

## System Architecture

```mermaid
flowchart TB
    DEV["Developer / GitHub"] --> CI["GitHub Actions"]
    DEV --> TF["Terraform"]

    subgraph AWS["AWS Cloud - ap-southeast-2"]
        S3["S3 Terraform State"]
        SSM["AWS Systems Manager"]
        CW["Amazon CloudWatch"]
        SNS["Amazon SNS"]

        subgraph VPC["VPC - 10.0.0.0/16"]
            subgraph CONTROL["Control Node"]
                NAG["Nagios"]
                PY["Python Remediation Engine"]
                PS["Puppet Server"]
                DB["PuppetDB / PostgreSQL"]
                DASH["FastAPI Dashboard"]

                NAG --> PY
                PS --> DB
                NAG -.-> DASH
                PY -.-> DASH
            end

            W1["Web Node 1 - Nginx / Puppet Agent"]
            W2["Web Node 2 - Nginx / Puppet Agent"]
        end

        PY --> SSM
        SSM --> W1
        SSM --> W2

        NAG -->|"HTTP Monitoring"| W1
        NAG -->|"HTTP Monitoring"| W2

        W1 -->|"Puppet Catalog"| PS
        W2 -->|"Puppet Catalog"| PS

        PY --> SNS
        CONTROL --> CW
        CW --> SNS
    end

    TF --> S3
    TF -.-> VPC

    BROWSER["Authorized Operator"] -->|"SSM Port Forwarding"| SSM
    SSM --> DASH
```

Detailed architecture documentation:

- [Infrastructure Architecture](docs/architecture/infrastructure.md)
- [Remediation Pipeline](docs/architecture/remediation-pipeline.md)
- [CI/CD Architecture](docs/architecture/cicd-pipeline.md)
- [Dashboard Architecture](docs/architecture/dashboard-architecture.md)

## Technology Stack

| Category | Technologies |
|---|---|
| Cloud Infrastructure | AWS EC2, VPC, EBS |
| Infrastructure as Code | Terraform |
| Remote State | Amazon S3 |
| Configuration Management | Puppet, PuppetDB |
| Database | PostgreSQL |
| Monitoring | Nagios Core |
| Automation | Python, Boto3, Bash |
| Remote Execution | AWS Systems Manager |
| Observability | Amazon CloudWatch |
| Incident Notification | Amazon SNS |
| Backend Dashboard | FastAPI, Uvicorn |
| Frontend Dashboard | HTML, CSS, JavaScript |
| CI/CD | GitHub Actions |
| Security Analysis | Checkov, ShellCheck |
| Automated Testing | pytest |
| Operating System | Ubuntu 22.04 LTS |
| Web Server | Nginx |
| Service Management | systemd |
| Version Control | Git, GitHub |

## Implemented Features

### Infrastructure Provisioning

- Terraform-managed AWS infrastructure.
- Dedicated VPC and public subnet.
- One control node and two managed web nodes.
- Encrypted EBS volumes.
- Remote Terraform state with S3 locking.
- Restricted security group ingress.
- Dedicated IAM instance roles.

### Configuration Management and Discovery

- Puppet-managed Nginx installation and service state.
- Managed website content.
- Puppet Server and PuppetDB integration.
- PostgreSQL-backed PuppetDB.
- Dynamic Nagios configuration generation using exported resources.
- Operator-controlled resource collection and Nagios reload.

### Monitoring and Automated Remediation

- Continuous HTTP availability and content monitoring.
- HARD CRITICAL event filtering.
- Python-based failure classification.
- Policy-driven remediation and escalation.
- EC2 discovery using Boto3 and resource tags.
- Restricted SSM command execution.
- Puppet desired-state restoration.
- HTTP recovery verification.

### Remediation Safeguards

- Host allowlisting.
- Per-host execution locking.
- Concurrent duplicate prevention.
- Ten-minute cooldown.
- Bounded retries with exponential backoff.
- Persistent pending-command state.
- Operator reconciliation for uncertain command outcomes.
- Structured incident logging.
- Escalation when recovery cannot be confirmed.

### Observability

- Centralized Nagios and remediation logs.
- CloudWatch Agent integration.
- Custom remediation metrics.
- CloudWatch operational alarms.
- SNS incident escalation.
- Seven-day CloudWatch log retention.

### CI/CD

- Python 3.10 and 3.12 automated testing.
- Terraform formatting and validation.
- Checkov infrastructure security analysis.
- Puppet manifest and template validation.
- Bash syntax and ShellCheck validation.
- Independent remediation and dashboard deployment archives.
- SHA256 artifact integrity verification.
- Controlled manual AWS deployment.

## Automated Remediation Workflow

```mermaid
flowchart TD
    A["Infrastructure Failure"] --> B["Nagios Detection"]
    B --> C{"HARD CRITICAL?"}
    C -->|No| D["Continue Monitoring"]
    C -->|Yes| E["Python Remediation Engine"]
    E --> F["Classification and Policy Evaluation"]
    F --> G{"Remediation Eligible?"}
    G -->|Ignore or Skip| H["Record Event"]
    G -->|Escalate| I["SNS Notification"]
    G -->|Remediate| J["Lock and Cooldown Checks"]
    J --> K["AWS SSM Run Command"]
    K --> L["Puppet Desired-State Restoration"]
    L --> M["HTTP Recovery Verification"]
    M --> N{"Recovery Verified?"}
    N -->|Yes| O["Record Successful Recovery"]
    N -->|No| P["Bounded Retry or Escalation"]
    P --> I
    O --> D
```

The detailed remediation architecture documents command-state
handling, retry restrictions and uncertain execution outcomes.

## Infrastructure Inventory

| Host | Instance Type | Role |
|---|---|---|
| phoenixops-control | m7i-flex.large | Monitoring, automation and dashboard |
| phoenixops-web-1 | t3.micro | Managed web server |
| phoenixops-web-2 | t3.micro | Managed web server |

| Infrastructure Setting | Value |
|---|---|
| AWS Region | ap-southeast-2 |
| Availability Zone | ap-southeast-2a |
| VPC CIDR | 10.0.0.0/16 |
| Subnet CIDR | 10.0.1.0/24 |
| Control Storage | 30 GiB gp3 |
| Web Storage | 10 GiB gp3 per node |

## Live Operations Dashboard

The PhoenixOps dashboard is deployed on the AWS control node
as a dedicated non-root systemd service.
![PhoenixOps Live Operations Dashboard](docs/screenshots/dashboard-overview.png)

### Dashboard Capabilities

- Live infrastructure health.
- Control-node service status.
- Web-node availability and content integrity.
- Interactive architecture inventory.
- Recovery success metrics.
- Recovery duration visualization.
- Structured incident history.
- Expandable incident timelines.
- Chaos engineering results.
- Manual and configured automatic refresh.

### Dashboard Access

The dashboard listens on 127.0.0.1:8000 and is accessed through
authorized AWS Systems Manager port forwarding.

No public dashboard listener is required.

### API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /api/info | Application information |
| GET | /api/health | API health |
| GET | /api/infrastructure | Infrastructure health |
| GET | /api/incidents | Incident history |
| GET | /api/analytics | Recovery analytics |

The dashboard is read-only and does not execute remediation.

## Chaos Engineering and Recovery Evaluation

Five controlled fault-injection experiments were conducted
against managed web infrastructure.

| Experiment | Failure Scenario | Detection | Recovery | Result |
|---|---|---:|---:|---|
| 001 | Nginx service stop | 15.645 s | 152.246 s | Success |
| 002 | Website file deletion | 41.887 s | 178.238 s | Success |
| 003 | Website file deletion | 32.716 s | 158.621 s | Success |
| 004 | Website content drift | 14.591 s | 140.491 s | Success |
| 005 | Nginx package removal | 27.817 s | 163.969 s | Success |

### Aggregate Results

| Metric | Result |
|---|---:|
| Total experiments | 5 |
| Successful recoveries | 5 |
| Failed experiments | 0 |
| Observed recovery rate | 100% |
| MTTD | 26.531 s |
| MTTR | 158.713 s |
| Mean remediation duration | 11.147 s |

Three experiment reports were generated automatically.
Two were reconstructed from historical evidence.

MTTD measures fault injection to initial detection.
MTTR measures fault injection to verified recovery.
Remediation duration measures the remediation execution interval.

The recovery measurements include monitoring confirmation delays.

### Experiment Evidence

- [Chaos Validation Report](docs/test-results/phase-13-chaos-validation.md)
- [Structured Experiment Results](docs/test-results/phase-13/experiment-results.json)

## Security and Cost Optimization

- Dedicated IAM roles.
- Scoped SSM remediation permissions.
- Restricted security group ingress.
- No public inbound SSH access.
- IMDSv2 enforcement.
- Encrypted EBS storage.
- Protected Terraform state storage.
- Authenticated Nagios access.
- Dedicated non-root dashboard service account.
- Read-only dashboard data permissions.
- Systemd application hardening.
- Local log rotation for selected operational logs.
- Seven-day CloudWatch log retention.
- AWS monthly budget alerts.
- EC2 instances stopped when not required.

See [Security Exceptions](docs/security-exceptions.md) and
[Security Validation](docs/test-results/phase-14-security-validation.md).

## Repository Structure

```text
PhoenixOps/
|-- terraform/
|-- puppet/
|   |-- manifests/
|   `-- modules/
|-- nagios/
|   |-- configs/
|   |-- plugins/
|   `-- event_handlers/
|-- automation/
|   |-- config/
|   |-- remediation/
|   `-- chaos/
|-- dashboard/
|   |-- services/
|   `-- static/
|-- scripts/
|   |-- dashboard/
|   `-- security/
|-- tests/
|   |-- unit/
|   `-- dashboard/
|-- docs/
|   |-- architecture/
|   |-- screenshots/
|   `-- test-results/
|-- .github/
|   `-- workflows/
|-- requirements.txt
|-- requirements-dev.txt
|-- requirements-dashboard.txt
|-- requirements-dashboard-dev.txt
`-- README.md
```

## Local Development

Prerequisites:

- Git
- Python 3.10 or 3.12
- Terraform
- AWS CLI
- AWS Session Manager Plugin

Clone the repository:

```powershell
git clone https://github.com/Hemanth870-tech/PhoenixOps.git
cd PhoenixOps
```

Create a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
python -m pip install -r requirements-dev.txt -r requirements-dashboard-dev.txt
python -m pip check
```

Run automated tests:

```powershell
$env:AWS_EC2_METADATA_DISABLED = "true"
python -m pytest tests/ -q
```

Run the dashboard locally:

```powershell
python -m uvicorn dashboard.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000.

Local dashboard mode displays historical experiment results.
Live infrastructure and incident data require the corresponding
AWS-hosted monitoring sources.

## Documentation and Validation Evidence

| Document | Description |
|---|---|
| [Architecture Index](docs/architecture/README.md) | Complete architecture documentation |
| [Nagios Validation](docs/test-results/phase-7-nagios-validation.md) | Monitoring validation |
| [PuppetDB Discovery](docs/test-results/phase-8-puppetdb-discovery-validation.md) | Dynamic monitoring discovery |
| [Core Remediation](docs/test-results/phase-9-remediation-validation.md) | Automated recovery validation |
| [Python Remediation](docs/test-results/phase-10-python-remediation-validation.md) | Python engine and safeguards |
| [Observability](docs/test-results/phase-11-observability-validation.md) | CloudWatch and SNS integration |
| [CI/CD Validation](docs/test-results/phase-12-cicd-validation.md) | Automated validation and packaging |
| [Chaos Engineering](docs/test-results/phase-13-chaos-validation.md) | Fault injection and recovery metrics |
| [Security Validation](docs/test-results/phase-14-security-validation.md) | Security and cost controls |

## Known Limitations

- Single control node and single Availability Zone.
- Development and demonstration infrastructure rather than
  a highly available production environment.
- Manual PuppetDB resource collection and Nagios reload.
- Operator-controlled AWS deployment.
- GitHub-to-AWS OIDC integration deferred.
- CPU escalation tested using a simulated event.
- Live CPU, disk and host failure escalation not validated.
- Limited experimental sample of five recovery experiments.
- Two reconstructed historical experiment reports.
- No matched manual versus scheduled versus event-driven
  recovery benchmark.
- Public IPv4 addresses and outbound internet access retained.
- AWS budget alerts do not enforce a hard spending limit.

## Future Enhancements

- Multi-AZ infrastructure and control-plane redundancy.
- Automated monitoring discovery and configuration reload.
- GitHub Actions OIDC deployment integration.
- Expanded live failure and escalation testing.
- Comparative recovery performance benchmarking.
- Long-term recovery analytics and incident storage.
- Infrastructure and application scalability testing.

## Project Status

**Completed - December 5, 2026**

All fifteen implementation phases and final technical
acceptance checks have been completed.

PhoenixOps successfully demonstrates automated infrastructure
provisioning, configuration management, monitoring, event-driven
remediation, verified recovery and operational observability.

- 314 automated tests passed.
- 5 of 5 controlled recovery experiments succeeded.
- 3 of 3 infrastructure nodes verified healthy.
- All four GitHub Actions workflows passed.
- Final dashboard functional acceptance passed.

The project is complete within its documented development
and demonstration scope.

[Final Project Acceptance Report](docs/test-results/final-acceptance-report.md)

## Deployment and Operations

- [Deployment Guide](docs/deployment-guide.md)
- [Operational Runbook](docs/operations-runbook.md)
- [Known Limitations and Future Enhancements](docs/known-limitations.md)
- [Dashboard Validation Report](docs/test-results/phase-15-dashboard-validation.md)
- [Screenshot Evidence](docs/screenshots/README.md)
