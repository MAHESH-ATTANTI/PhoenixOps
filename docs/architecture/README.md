
# PhoenixOps Architecture Documentation

This directory contains the architecture documentation for
PhoenixOps — Self-Healing Web Infrastructure with Automated
Remediation Pipeline.

## Architecture Documents

| Document | Description |
|---|---|
| [Infrastructure Architecture](infrastructure.md) | AWS infrastructure, networking and node inventory |
| [Remediation Pipeline](remediation-pipeline.md) | Event-driven detection, recovery and escalation |
| [CI/CD Architecture](cicd-pipeline.md) | Automated validation and deployment packaging |
| [Dashboard Architecture](dashboard-architecture.md) | Application architecture, data sources and security |

## Supporting Evidence

- [Chaos Engineering Validation](../test-results/phase-13-chaos-validation.md)
- [Experiment Results](../test-results/phase-13/experiment-results.json)
- [Security Validation](../test-results/phase-14-security-validation.md)

## Project Architecture Principles

- Infrastructure as Code.
- Desired-state configuration management.
- Event-driven remediation.
- Least-privilege access.
- Bounded automation.
- Verified recovery.
- Structured incident logging.
- Read-only operational visibility.
- Reproducible deployment packaging.
- Cost-conscious cloud infrastructure.

## Scope

PhoenixOps is a functional AWS-hosted development and
demonstration environment.

Architecture diagrams represent implemented components and
configured workflows. Known limitations and deferred capabilities
are documented separately from validated functionality.
```
