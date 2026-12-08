
# PhoenixOps — Automated Remediation Pipeline

## Event-Driven Recovery

```mermaid
flowchart TD
    A["Infrastructure Failure"] --> B["Nagios Detection"]
    B --> C{"HARD CRITICAL?"}

    C -->|No| D["Continue Monitoring"]
    C -->|Yes| E["Python Event Handler"]

    E --> F["Failure Classification"]
    F --> G{"Remediation Policy"}

    G -->|Ignore| H["Record Ignored Event"]
    G -->|Escalate| I["Record Escalation"]
    G -->|Remediate| J["Host Lock and Cooldown Checks"]

    J --> K{"Eligible?"}
    K -->|No| L["Record Skipped Event"]
    K -->|Yes| M["Discover EC2 Instance"]

    M --> N["Persist Pending State"]
    N --> O["AWS SSM Run Command"]
    O --> P["Execute Puppet Agent"]
    P --> Q{"Command Result"}

    Q -->|Success| R["HTTP Recovery Verification"]
    Q -->|Confirmed Failure| S{"Retry Budget Available?"}
    Q -->|Uncertain Result| T["Retain Pending State"]

    S -->|Yes| O
    S -->|No| I

    T --> I

    R --> U{"Recovery Verified?"}
    U -->|Yes| V["Record Recovery Success"]
    U -->|No| I

    I --> W["Amazon SNS Notification"]

    V --> X["Incident Log"]
    W --> X
    H --> X
    L --> X

    X --> Y["CloudWatch Monitoring"]
    X --> Z["PhoenixOps Dashboard"]

    V --> D
```

## Supported Recovery Scenarios

| Failure Scenario | Recovery Action | Validation |
|---|---|---|
| Nginx service stopped | Puppet restores service | Live tested |
| Website file deleted | Puppet recreates file | Live tested |
| Website content drift | Puppet restores desired content | Live tested |
| Nginx package removed | Puppet reinstalls package | Live tested |

## Escalation Policies

| Failure Category | Policy |
|---|---|
| CPU utilization | Escalate |
| Disk utilization | Escalate |
| Host reachability | Escalate |

CPU escalation was tested using a simulated event.
Live CPU, disk and host failure escalation were not validated.

## Remediation Safeguards

- HARD CRITICAL event filtering.
- Host allowlisting.
- EC2 tag-based discovery.
- Per-host execution locking.
- 600-second cooldown.
- Maximum of three remediation attempts.
- Bounded retry and execution budgets.
- Persistent pending-command state.
- HTTP status and content verification.
- Structured JSON incident logging.
- Escalation when recovery cannot be confirmed.

## Observed Recovery Performance

| Metric | Result |
|---|---:|
| Experiments | 5 |
| Unique failure scenarios | 4 |
| Successful recoveries | 5 |
| Failed experiments | 0 |
| Observed recovery rate | 100% |
| Mean Time to Detect | 26.531 seconds |
| Mean Time to Recover | 158.713 seconds |
| Mean remediation duration | 11.147 seconds |

Three experiment reports were generated automatically.
Two were reconstructed from historical evidence.

These results describe the five observed experiments and do not
represent a guaranteed recovery rate for future failures.

## Evidence

- [Chaos validation report](../test-results/phase-13-chaos-validation.md)
- [Experiment results](../test-results/phase-13/experiment-results.json)
```
