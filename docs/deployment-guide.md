
# PhoenixOps Deployment Guide

## 1. Prerequisites

- AWS account with appropriate IAM permissions.
- Git and GitHub.
- Terraform.
- Python 3.10 or 3.12.
- AWS CLI and Session Manager Plugin.
- VS Code.
- Valid Puppet Core installation access.

## 2. Clone the Repository

```bash
git clone https://github.com/Hemanth870-tech/PhoenixOps.git
cd PhoenixOps
```

## 3. Local Environment

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1

python -m pip install -r requirements-dev.txt -r requirements-dashboard-dev.txt
python -m pip check
```

Run automated tests:

```powershell
$env:AWS_EC2_METADATA_DISABLED = "true"
python -m pytest tests/ -q
```

## 4. AWS Infrastructure Provisioning

Configure the AWS authentication profile and Terraform backend
before provisioning infrastructure.

Deployment configuration:

- Region: ap-southeast-2
- Environment: dev
- Control nodes: 1
- Web nodes: 2
- VPC: 10.0.0.0/16
- Subnet: 10.0.1.0/24

Review the Terraform variables and backend configuration.

```bash
cd terraform

terraform init
terraform fmt -check
terraform validate
terraform plan -out=tfplan
```

Review the complete plan before applying.

```bash
terraform apply tfplan
```

Never apply unexpected resource replacement or destruction.

Existing deployments must use their existing Terraform state.
Do not create duplicate infrastructure or overwrite remote state.

## 5. Configuration Management

Configure the control node with:

- Puppet Server.
- PuppetDB.
- PostgreSQL.
- Nagios Core.
- Apache.
- CloudWatch Agent.
- Python remediation engine.

Configure the managed web nodes with:

- Puppet Agent.
- AWS Systems Manager Agent.
- Puppet-managed Nginx.
- Managed website content.

Establish Puppet certificate trust and validate the Puppet
configuration before applying catalogs.

Collect exported monitoring resources on the control node
and validate Nagios before reloading its configuration.

See the Phase 7 and Phase 8 validation reports for
monitoring and discovery evidence.

## 6. Deployment Artifact Generation

Open the GitHub Actions Deployment Package workflow.

Run the workflow against the intended main-branch commit.

Download and extract the generated artifact containing:

- phoenixops-deployment.tar.gz
- phoenixops-dashboard.tar.gz
- SHA256SUMS
- release-info.txt
- archive-contents.txt
- dashboard-archive-contents.txt

Verify archive integrity on Linux:

```bash
sha256sum -c SHA256SUMS
```

Review the release commit and archive contents.

Transfer validated archives through an authorized channel.
Do not expose deployment artifacts through public storage.

## 7. Remediation Engine Deployment

Production application directory:

    /opt/phoenixops/python

Nagios event-handler wrapper:

    /opt/phoenixops/remediation/remediate-python.sh

Runtime configuration:

    automation/config/remediation.json

Preserve the existing runtime configuration, incident logs,
pending-command state and execution locks during upgrades.

The application must remain root-owned with restricted
Nagios access.

Install runtime dependencies in the application's
dedicated Python virtual environment.

Validate the remediation configuration, Python tests,
event-handler syntax and Nagios configuration before activation.

## 8. Dashboard Deployment

The dashboard archive is installed independently of the
remediation engine.

Application directory:

    /opt/phoenixops/dashboard-app

The following commands assume a validated archive is available
in the current directory on the control node.

For an existing deployment, stop the dashboard service and
back up its application directory before replacing files.

Run as root:

```bash
install -d -m 0755 /opt/phoenixops/dashboard-app

tar --no-same-owner --no-same-permissions \
    -xzf phoenixops-dashboard.tar.gz \
    -C /opt/phoenixops/dashboard-app

cd /opt/phoenixops/dashboard-app

python3 -m venv .venv

.venv/bin/python -m pip install --upgrade pip

.venv/bin/python -m pip install \
    -r requirements-dashboard-dev.txt

.venv/bin/python -m pip check

.venv/bin/python -m pytest tests/dashboard -q
```

Configure permissions after the monitoring data sources exist:

```bash
bash scripts/dashboard/configure-permissions.sh
```

Install and validate the systemd service:

```bash
install -m 0644 \
    scripts/dashboard/phoenixops-dashboard.service \
    /etc/systemd/system/phoenixops-dashboard.service

systemd-analyze verify \
    /etc/systemd/system/phoenixops-dashboard.service

systemctl daemon-reload

systemctl enable --now phoenixops-dashboard
```

Verify application health:

```bash
systemctl is-active phoenixops-dashboard

curl -fsS http://127.0.0.1:8000/api/health

ss -ltnp 'sport = :8000'
```

The dashboard must listen only on 127.0.0.1:8000.

## 9. Secure Dashboard Access

From local PowerShell:

```powershell
aws ssm start-session `
  --target <CONTROL_INSTANCE_ID> `
  --document-name AWS-StartPortForwardingSession `
  --parameters portNumber=8000,localPortNumber=8001 `
  --profile phoenixops `
  --region ap-southeast-2
```

Replace CONTROL_INSTANCE_ID with the actual control instance ID.

Open:

    http://localhost:8001

Keep the port-forwarding session active.

## 10. Post-Deployment Validation

- All required control-node services are active.
- Both managed web nodes return healthy HTTP responses.
- Nagios configuration contains no validation errors.
- Puppet configuration is valid.
- Dashboard API responds successfully.
- Infrastructure health is accurately represented.
- Incident history and experiment results are available.
- Automated tests pass.
- Dashboard permissions remain read-only.

## 11. Rollback

If deployment validation fails:

1. Stop the affected application service.
2. Restore the previous validated application backup.
3. Restore its matching dependencies and configuration.
4. Validate configuration before restarting.
5. Verify service health and monitoring.

Do not delete remediation state, active locks or incident evidence.

## Deployment Scope

This guide documents the implemented deployment architecture
and application deployment procedure.

It is not a fully unattended infrastructure bootstrap script.
Initial Puppet, Nagios, IAM and CloudWatch configuration
requires the corresponding environment-specific setup.

AWS deployment remains operator-controlled.
```
