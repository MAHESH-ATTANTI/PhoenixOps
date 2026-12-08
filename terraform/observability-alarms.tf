
locals {
  phoenixops_alarm_definitions = {
    verification_failure = {
      metric_name = "VerificationFailures"
      description = "PhoenixOps recovery verification failed."
      threshold   = 1
      period      = 60
      statistic   = "Sum"
      unit        = "Count"
    }

    escalation_required = {
      metric_name = "EscalationsRequired"
      description = "PhoenixOps incident requires escalation."
      threshold   = 1
      period      = 60
      statistic   = "Sum"
      unit        = "Count"
    }

    slow_recovery = {
      metric_name = "RecoveryDurationSeconds"
      description = "PhoenixOps verified recovery duration reached 60 seconds."
      threshold   = 60
      period      = 60
      statistic   = "Maximum"
      unit        = "Seconds"
    }

    frequent_remediation = {
      metric_name = "RemediationCommandsDispatched"
      description = "PhoenixOps dispatched at least three remediation commands within five minutes."
      threshold   = 3
      period      = 300
      statistic   = "Sum"
      unit        = "Count"
    }
  }
}

resource "aws_cloudwatch_metric_alarm" "phoenixops" {
  for_each = local.phoenixops_alarm_definitions

  alarm_name        = "${local.name_prefix}-${replace(each.key, "_", "-")}"
  alarm_description = each.value.description

  namespace   = local.phoenixops_metric_namespace
  metric_name = each.value.metric_name
  statistic   = each.value.statistic
  unit        = each.value.unit

  period              = each.value.period
  evaluation_periods  = 1
  datapoints_to_alarm = 1

  threshold           = each.value.threshold
  comparison_operator = "GreaterThanOrEqualToThreshold"

  treat_missing_data = "notBreaching"
  actions_enabled    = true

  alarm_actions = [
    aws_sns_topic.alerts.arn
  ]

  ok_actions                = []
  insufficient_data_actions = []

  depends_on = [
    aws_cloudwatch_log_metric_filter.incident_counts,
    aws_cloudwatch_log_metric_filter.recovery_duration
  ]

  tags = {
    Project     = "PhoenixOps"
    Environment = "dev"
    ManagedBy   = "Terraform"
    Purpose     = "Automated Incident Alerting"
  }
}
