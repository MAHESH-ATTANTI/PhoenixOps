
# PhoenixOps — Infrastructure Architecture

## Architecture Overview

PhoenixOps implements event-driven infrastructure recovery using
Terraform, Puppet, Nagios, Python and AWS Systems Manager.

## Infrastructure Diagram

```mermaid
flowchart TB
    subgraph LOCAL["Local Development Environment"]
        DEV["VS Code / PowerShell"]
        TF["Terraform"]
        BROWSER["Dashboard Browser"]
    end

    subgraph GITHUB["GitHub"]
        REPO["PhoenixOps Repository"]
        CI["GitHub Actions"]
        REPO --> CI
    end

    subgraph AWS["AWS Cloud — ap-southeast-2"]
        S3["Amazon S3 - Terraform State"]
        SSM["AWS Systems Manager"]
        CW["Amazon CloudWatch"]
        SNS["Amazon SNS"]
        IAM["AWS IAM"]
        BUDGET["AWS Budgets"]

        subgraph VPC["VPC — 10.0.0.0/16"]
            IGW["Internet Gateway"]

            subgraph SUBNET["Public Subnet — 10.0.1.0/24"]
                subgraph CONTROL["Control Node — m7i-flex.large"]
                    NAGIOS["Nagios"]
                    PYTHON["Python Remediation Engine"]
                    PUPPET["Puppet Server"]
                    PDB["PuppetDB"]
                    PG["PostgreSQL"]
                    DASH["FastAPI Dashboard"]
                    APACHE["Apache / Nagios UI"]
                    CWA["CloudWatch Agent"]

                    NAGIOS --> PYTHON
                    PUPPET --> PDB
                    PDB --> PG
                    NAGIOS --> APACHE
                    NAGIOS -.-> DASH
                    PYTHON -.-> DASH
                end

                subgraph WEB1["Web Node 1 — t3.micro"]
                    NG1["Nginx"]
                    PA1["Puppet Agent"]
                    SA1["SSM Agent"]
                    PA1 --> NG1
                end

                subgraph WEB2["Web Node 2 — t3.micro"]
                    NG2["Nginx"]
                    PA2["Puppet Agent"]
                    SA2["SSM Agent"]
                    PA2 --> NG2
                end
            end
        end
    end

    DEV --> REPO
    DEV --> TF
    TF --> S3
    TF -.-> VPC
    BROWSER -->|"SSM Port Forwarding"| SSM
    SSM -->|"Loopback Port 8000"| DASH

    NAGIOS -->|"HTTP / ICMP"| NG1
    NAGIOS -->|"HTTP / ICMP"| NG2

    PA1 -->|"TCP 8140"| PUPPET
    PA2 -->|"TCP 8140"| PUPPET

    PYTHON -->|"Run Command"| SSM
    SSM --> SA1
    SSM --> SA2

    SA1 --> PA1
    SA2 --> PA2

    CWA --> CW
    PYTHON --> SNS
    CW --> SNS

    IAM -.-> CONTROL
    IAM -.-> WEB1
    IAM -.-> WEB2

    IGW --- SUBNET
```

## Infrastructure Inventory

| Component | Configuration |
|---|---|
| AWS Region | ap-southeast-2 |
| Availability Zone | ap-southeast-2a |
| VPC | 10.0.0.0/16 |
| Subnet | 10.0.1.0/24 |
| Operating System | Ubuntu 22.04 LTS |
| Control Instance | m7i-flex.large |
| Web Instances | 2 x t3.micro |
| Control Storage | 30 GiB gp3 |
| Web Storage | 10 GiB gp3 per instance |
| Terraform Backend | Amazon S3 |

## Node Inventory

| Hostname | Private IP | Role |
|---|---|---|
| phoenixops-control | 10.0.1.167 | Monitoring and remediation |
| phoenixops-web-1 | 10.0.1.217 | Managed web server |
| phoenixops-web-2 | 10.0.1.245 | Managed web server |

## Network Access

| Source | Destination | Protocol |
|---|---|---|
| Control node | Web nodes | TCP 80 |
| Control node | Web nodes | ICMP |
| Web nodes | Control node | TCP 8140 |
| Authorized operator | Dashboard | SSM port forwarding |
| Authorized operator | Nagios UI | SSM port forwarding |

## Security Controls

- No public inbound SSH access.
- AWS Systems Manager for administrative sessions.
- Encrypted EBS storage.
- IMDSv2 required.
- Restricted security group ingress.
- Scoped remediation permissions.
- Dashboard runs as a dedicated non-root user.
- Dashboard listens only on 127.0.0.1:8000.
- Read-only access to monitoring and recovery data.
- Terraform state stored in a protected S3 bucket.

## Architecture Boundaries

The infrastructure uses one Availability Zone and one control node.
It is a development and demonstration environment rather than a
high-availability production cluster.

Public IPv4 addresses and outbound internet access are retained.
No NAT Gateway, load balancer or managed database is deployed.

The dashboard reports observed infrastructure health and historical
recovery performance. It does not execute remediation commands.
```
