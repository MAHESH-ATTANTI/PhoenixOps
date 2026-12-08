# PhoenixOps — Security Exceptions

## Environment

Development and demonstration infrastructure on AWS.

| Check ID | Justification | Future action |
|---|---|---|
| CKV_AWS_88 | Public IP addresses provide internet connectivity without a NAT Gateway. Inbound traffic is restricted. | Evaluate private subnet architecture for production. |
| CKV_AWS_126 | Basic EC2 monitoring is sufficient for initial development. | Evaluate detailed monitoring during CloudWatch integration. |
| CKV2_AWS_11 | VPC Flow Logs are deferred to avoid additional logging costs during initial development. | Evaluate during security hardening. |
| CKV_AWS_260 | Apparent false positive. HTTP ingress references the control server security group rather than a public CIDR. | Verify deployed security group rules and reassess with future Checkov versions. |

## Compensating Controls

- IMDSv2 enforcement.
- Encrypted EBS volumes.
- Restricted inbound traffic.
- No public SSH or RDP access.
- IAM-based authentication.
- Restricted default VPC security group.

These exceptions are specific to the development environment and must be reassessed before production deployment.