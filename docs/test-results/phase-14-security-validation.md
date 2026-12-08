# Phase 14 - Security and Cost Optimization

## Objective

Review infrastructure security, harden Linux services,
protect repository contents, configure log retention,
and remove unnecessary deployment resources.

## Infrastructure Security

- Dedicated IAM roles for control and web servers.
- EC2-specific IAM trust relationships.
- Restricted SSM remediation permissions.
- Project-specific SNS publishing permissions.
- Security group-based inbound access restrictions.
- No inbound SSH rule in project security groups.
- IMDSv2 enforcement.
- Encrypted gp3 EBS volumes.
- Terraform destruction protection.
- Restricted default security group.

## Linux and Application Security

- PostgreSQL restricted to loopback.
- PuppetDB restricted to loopback.
- Nagios Digest authentication and local access restrictions.
- Restricted application and log file permissions.
- No world-writable files detected in scanned application paths.
- Automatic update timers enabled on all three servers.
- Unnecessary rpcbind service and socket disabled.
- TCP and UDP port 111 listener removed.
- All SSM agents operational.

## Repository Security

- Sensitive tracked filename scan completed.
- Credential pattern scan completed.
- No matches detected in the scanned repository content.
- Gitignore configuration reviewed.

## Log Management

- Daily rotation configured for event-handler.log and remediation.log.
- Fourteen rotated log files retained.
- Compression and delayed compression enabled.
- Maximum size threshold configured at 10 MB.
- Rotated log permissions restricted to nagios.
- Logrotate configuration debug validation passed.
- CloudWatch log retention retained at seven days.
- Incident history preserved for dashboard integration.

## Cost Optimization

- Existing EC2 instance sizes retained.
- Existing encrypted gp3 storage retained.
- AWS promotional credits reviewed.
- Total awarded credits: USD 120.
- Existing monthly budget retained.
- No additional paid infrastructure introduced.

## Resource Cleanup

- Temporary deployment S3 bucket cleanup user-confirmed.
- Terraform remote state bucket preserved.
- Temporary server deployment archives removed.
- Temporary staging directories removed.
- Deployment backups preserved: 568 KB.
- All five chaos experiment reports preserved.

## Final Validation

| Validation | Result |
|---|---|
| Core services | 6/6 active |
| Web servers | 2/2 healthy |
| Apache configuration | PASS |
| Nagios configuration warnings | 0 |
| Nagios configuration errors | 0 |
| RPC listener removal | PASS |
| Logrotate configuration | PASS |
| Recovery reports preserved | 5/5 |
| Terraform resources added | 0 |
| Terraform resources changed | 0 |
| Terraform resources destroyed | 0 |
| Final Terraform plan exit code | 0 |

## Accepted Trade-offs and Limitations

- Public IPv4 addresses retained.
- Outbound IPv4 access remains unrestricted.
- UFW remains inactive; network restrictions rely on AWS security groups.
- SSH listeners retained without project inbound SSH rules.
- Full effective IAM permission analysis and MFA verification remain incomplete.
- Security update timers do not establish current patch compliance.
- Repository scanning does not cover complete Git history.
- Scheduled log rotation execution has not yet been observed.
- Local incident history does not yet have bounded retention.
- AWS credit review is not a complete monthly cost audit.
- Unused EC2 resource inventory was not fully verified.
- S3 cleanup was user-confirmed rather than independently verified.

## Conclusion

The scoped security hardening and cost optimization tasks
were completed without modifying Terraform-managed infrastructure.
All final service and infrastructure validation checks passed.
