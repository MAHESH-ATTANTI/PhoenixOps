
# ============================================================
# PhoenixOps - Observability Infrastructure
# Phase 11: CloudWatch Logs and Amazon SNS
# ============================================================

# ------------------------------------------------------------
# CloudWatch Log Groups
# ------------------------------------------------------------

resource "aws_cloudwatch_log_group" "incidents" {
  name              = "/${var.project_name}/${var.environment}/incidents"
  retention_in_days = 7

  tags = {
    Name      = "${local.name_prefix}-incident-logs"
    Project   = "PhoenixOps"
    Component = "Observability"
  }
}

resource "aws_cloudwatch_log_group" "nagios" {
  name              = "/${var.project_name}/${var.environment}/nagios"
  retention_in_days = 7

  tags = {
    Name      = "${local.name_prefix}-nagios-logs"
    Project   = "PhoenixOps"
    Component = "Observability"
  }
}

resource "aws_cloudwatch_log_group" "remediation" {
  name              = "/${var.project_name}/${var.environment}/remediation"
  retention_in_days = 7

  tags = {
    Name      = "${local.name_prefix}-remediation-logs"
    Project   = "PhoenixOps"
    Component = "Observability"
  }
}

# ------------------------------------------------------------
# SNS Topic
# ------------------------------------------------------------

resource "aws_sns_topic" "alerts" {
  name         = "${local.name_prefix}-alerts"
  display_name = "PhoenixOps Alerts"

  tags = {
    Name      = "${local.name_prefix}-alerts"
    Project   = "PhoenixOps"
    Component = "Observability"
  }
}

# ------------------------------------------------------------
# Observability Outputs
# ------------------------------------------------------------

output "sns_alert_topic_arn" {
  description = "SNS topic ARN for PhoenixOps incident alerts"
  value       = aws_sns_topic.alerts.arn
}

output "cloudwatch_incident_log_group" {
  description = "CloudWatch log group for Python incident logs"
  value       = aws_cloudwatch_log_group.incidents.name
}

output "cloudwatch_nagios_log_group" {
  description = "CloudWatch log group for Nagios logs"
  value       = aws_cloudwatch_log_group.nagios.name
}

output "cloudwatch_remediation_log_group" {
  description = "CloudWatch log group for remediation logs"
  value       = aws_cloudwatch_log_group.remediation.name
}
