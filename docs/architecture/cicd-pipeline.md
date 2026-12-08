
# PhoenixOps — CI/CD Architecture

## Pipeline Overview

PhoenixOps uses GitHub Actions for automated code validation,
configuration validation, infrastructure validation and controlled
deployment packaging.

## CI/CD Architecture

```mermaid
flowchart TD
    DEV["Developer - VS Code"] --> GIT["Git Commit and Push"]
    GIT --> REPO["GitHub Repository"]

    REPO --> TRIGGER["Push or Pull Request"]

    TRIGGER --> PY["Python CI"]
    TRIGGER --> CFG["Configuration CI"]
    TRIGGER --> TF["Terraform CI"]

    PY --> P310["Python 3.10 Tests"]
    PY --> P312["Python 3.12 Tests"]

    CFG --> PUP["Puppet Manifest and EPP Validation"]
    CFG --> SH["Bash Syntax and ShellCheck"]

    TF --> VAL["Terraform Validation"]
    TF --> SEC["Checkov Security Analysis"]

    P310 --> RESULT["CI Results"]
    P312 --> RESULT
    PUP --> RESULT
    SH --> RESULT
    VAL --> RESULT
    SEC --> RESULT

    REPO --> MANUAL["Manual Workflow Dispatch"]
    MANUAL --> TEST["Dependency and Test Validation"]
    TEST --> PACKAGE["Deployment Packaging"]

    PACKAGE --> REM["Remediation Archive"]
    PACKAGE --> DASH["Dashboard Archive"]

    REM --> SHA["Archive and SHA256 Verification"]
    DASH --> SHA

    SHA --> ART["GitHub Deployment Artifact"]
    ART --> OP["Authorized Operator"]
    OP --> SSM["AWS Systems Manager"]
    SSM --> AWS["Controlled AWS Deployment"]
    AWS --> SMOKE["Post-deployment Validation"]
```

## Workflow Inventory

| Workflow | File | Trigger |
|---|---|---|
| Python CI | python-ci.yml | Push, PR, manual |
| Configuration CI | configuration-ci.yml | Push, PR, manual |
| Terraform CI | terraform-ci.yml | Infrastructure changes and configured triggers |
| Deployment Package | deployment-package.yml | Manual |

## Python CI

- Python 3.10 and 3.12 test matrix.
- Dependency installation and compatibility checks.
- Remediation and chaos configuration validation.
- Historical experiment JSON validation.
- Automated remediation, chaos and dashboard tests.
- JUnit XML test reports.
- Seven-day test artifact retention.

## Configuration CI

- Puppet manifest syntax validation.
- Puppet EPP template validation.
- Bash syntax validation.
- ShellCheck static analysis.

## Terraform CI

- Terraform configuration validation.
- Infrastructure security analysis using Checkov.
- Infrastructure changes remain operator-controlled.

## Deployment Artifacts

The deployment workflow generates two independent archives.

### Remediation Archive

- Python remediation engine.
- Chaos engineering automation.
- Runtime configuration.
- Unit tests.
- Python dependencies.
- Nagios event-handler wrapper.

### Dashboard Archive

- FastAPI application.
- HTML, CSS and JavaScript frontend.
- Dashboard service modules.
- Automated dashboard tests.
- Pinned dashboard dependencies.
- Systemd service configuration.
- ACL permission configuration script.
- Historical experiment results.

### Release Metadata

- SHA256SUMS
- release-info.txt
- archive-contents.txt
- dashboard-archive-contents.txt

Artifacts are retained for seven days.

## Security Controls

- Read-only GitHub workflow permissions.
- No AWS deployment credentials required by the packaging workflow.
- Dependency compatibility validation.
- Automated test gates.
- Archive content verification.
- SHA256 integrity verification.
- Operator-controlled deployment.

## Validation Evidence

| Validation | Observed Result |
|---|---|
| Local automated tests | 314 passed, 1 skipped |
| Production dashboard tests | 38 passed |
| Python CI run 4 | Passed |
| Configuration CI run 5 | Passed |
| Deployment Package run 2 | Passed |
| Dashboard deployment commit | 261b1e7 |

## Deployment Boundaries

Continuous integration and deployment packaging are automated.

Actual AWS deployment remains manually controlled through authorized
administrative access. GitHub Actions does not automatically modify
the running infrastructure.

GitHub-to-AWS OIDC deployment integration is deferred.
```
