# Phase 8 — PuppetDB and Automated Nagios Discovery

## 1. Objective

Integrate PuppetDB with Puppet Server and implement dynamic Nagios monitoring configuration using Puppet exported resources.

## 2. Infrastructure

| Component | Instance Type | Private IP |
|---|---|---|
| Control Server | m7i-flex.large | 10.0.1.167 |
| Web Server 1 | t3.micro | 10.0.1.217 |
| Web Server 2 | t3.micro | 10.0.1.245 |

- AWS Region: ap-southeast-2
- Operating System: Ubuntu 22.04 LTS
- Puppet Environment: production
- Total EC2 Instances: 3

## 3. Software Versions

| Component | Version |
|---|---|
| Puppet Agent | 8.22.3 |
| Puppet Server | 8.9.14 |
| PuppetDB | 8.10.21 |
| PuppetDB Termini | 8.10.21 |
| PostgreSQL | 14.24 |
| Nagios Core | 4.4.6 |
| Apache2 | 2.4.52 |

## 4. Implementation

- Installed PostgreSQL and configured a dedicated PuppetDB database.
- Installed PuppetDB and configured authenticated TLS communication.
- Integrated Puppet Server with PuppetDB.
- Enabled storage of facts, catalogs, reports and exported resources.
- Implemented the phoenixops_monitoring Puppet module.
- Created an EPP template for dynamic Nagios host and service definitions.
- Configured Puppet exported resources and resource collection.
- Provisioned a second web server using Terraform.
- Configured Puppet Agent and manually approved its certificate.
- Applied the web server configuration through Puppet.
- Generated Nagios monitoring definitions for both web servers.
- Validated and reloaded Nagios.
- Removed obsolete static monitoring configurations from the active configuration directory.

## 5. Discovery Validation

| Metric | Before Web-2 Discovery | After Web-2 Discovery |
|---|---:|---:|
| Monitored Hosts | 2 | 3 |
| Monitored Services | 9 | 11 |
| Nagios Commands | 180 | 180 |
| Configuration Warnings | 0 | 0 |
| Configuration Errors | 0 | 0 |

Both web servers were successfully monitored for HTTP availability and HTTP content integrity.

## 6. Test Results

| Test | Result |
|---|---|
| PostgreSQL connectivity | PASS |
| PuppetDB TLS connectivity | PASS |
| Puppet Server integration | PASS |
| Facts collection | PASS |
| Catalog storage | PASS |
| Report storage | PASS |
| Exported resource storage | PASS |
| Second web server provisioning | PASS |
| Puppet certificate authentication | PASS |
| Nginx installation and configuration | PASS |
| Puppet discovery dry run | PASS |
| Dynamic configuration generation | PASS |
| Existing Web-1 configuration preservation | PASS |
| Nagios configuration validation | PASS |
| Nagios configuration reload | PASS |
| Web-2 HTTP availability | PASS |
| Web-2 HTTP content integrity | PASS |
| Puppet idempotency | PASS |
| Local Puppet source synchronization | PASS |
| Local Nagios source synchronization | PASS |
| Terraform configuration validation | PASS |

## 7. Discovery Recovery and Idempotency

During validation, a conditional rollback procedure was accidentally executed, temporarily removing the Web-2 monitoring configuration.

The configuration was regenerated through Puppet, validated and loaded into Nagios.

- Recovery Puppet exit code: 2
- Recovery catalog application time: 0.03 seconds
- Final idempotency exit code: 0
- Final catalog application time: 0.02 seconds
- Existing Web-1 configuration checksum: Unchanged
- Final monitored hosts: 3
- Final monitored services: 11

Catalog application times are not end-to-end discovery or recovery times.

## 8. Final Control Server Health

| Component | Status |
|---|---|
| Puppet Server | Active |
| PuppetDB | Active |
| PostgreSQL | Active |
| Nagios Core | Active |
| Apache2 | Active |

- Failed systemd units: 0
- PuppetDB registered nodes: 3
- Latest report status: Unchanged for all three nodes
- Root filesystem capacity: 29 GB
- Root filesystem usage: 12%

## 9. Security Controls

- PostgreSQL restricted to localhost.
- PuppetDB HTTPS endpoint restricted to localhost.
- TLS client certificate authentication enabled.
- Puppet certificate autosigning disabled.
- Dedicated PostgreSQL database role.
- Nagios dashboard accessed through AWS Systems Manager port forwarding.
- Apache Digest authentication enabled.
- Database passwords and private keys excluded from version control.
- Sanitized configuration templates maintained in the repository.

## 10. Terraform Safeguards

- Ubuntu AMI pinned to prevent unintended instance replacement.
- Instance destruction protection enabled through Terraform lifecycle rules.
- Web server instance count increased to two.
- Existing infrastructure preserved during Web-2 provisioning.
- Terraform formatting and configuration validation completed successfully.

## 11. Source Synchronization

SHA256 checksum comparisons confirmed that five Puppet source files and three Nagios configuration files matched the deployed Control Server files.

Git attributes were configured to preserve LF line endings.

The Apache configuration contains a trailing blank line intentionally preserved for byte-for-byte consistency.

## 12. Current Limitations

- Puppet resource collection and Nagios reload are manually initiated.
- Fully unattended discovery orchestration remains pending.
- Automatic removal of stale monitoring configurations is not yet implemented.
- Safe automated configuration promotion requires further implementation.
- Automated failure remediation will be implemented in subsequent phases.

## 13. Conclusion

PuppetDB integration and dynamic Nagios configuration generation were successfully implemented and tested.

The second web server was added to the monitoring configuration using Puppet exported resources without manually creating its individual Nagios host and service definitions.

The final validated monitoring configuration contains three hosts and eleven services with zero configuration warnings or errors.

## 14. Deployment Notes and Pending Evidence

- The validated deployment uses web_instance_count = 2
  in the local terraform.tfvars file.
- terraform.tfvars is intentionally excluded from version control.
- The Ubuntu AMI is pinned to ami-0663918c81e287db1
  in ap-southeast-2.
- Terraform prevent_destroy protection must be deliberately
  reviewed before infrastructure decommissioning or scale-down.
- Screenshot evidence remains pending archival.
- Functional validation was completed using command outputs,
  service status checks, checksums and Nagios runtime checks.
