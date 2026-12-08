
locals {
  phoenixops_count_metrics = {
    failures_detected = {
      event       = "FAILURE_DETECTED"
      metric_name = "FailuresDetected"
    }

    commands_dispatched = {
      event       = "COMMAND_DISPATCHED"
      metric_name = "RemediationCommandsDispatched"
    }

    successful_recoveries = {
      event       = "RECOVERY_VERIFIED"
      metric_name = "SuccessfulRecoveries"
    }

    verification_failures = {
      event       = "VERIFICATION_FAILED"
      metric_name = "VerificationFailures"
    }

    escalations_required = {
      event       = "ESCALATION_REQUIRED"
      metric_name = "EscalationsRequired"
    }
  }

  phoenixops_metric_namespace = "PhoenixOps/dev"
}

resource "aws_cloudwatch_log_metric_filter" "incident_counts" {
  for_each = local.phoenixops_count_metrics

  name           = "${local.name_prefix}-${each.key}"
  log_group_name = aws_cloudwatch_log_group.incidents.name
  pattern        = "{ $.event = \"${each.value.event}\" }"

  metric_transformation {
    name      = each.value.metric_name
    namespace = local.phoenixops_metric_namespace
    value     = "1"
    unit      = "Count"
  }
}

resource "aws_cloudwatch_log_metric_filter" "recovery_duration" {
  name           = "${local.name_prefix}-recovery-duration"
  log_group_name = aws_cloudwatch_log_group.incidents.name

  pattern = "{ ($.event = \"RECOVERY_VERIFIED\") && ($.details.duration_seconds >= 0) }"

  metric_transformation {
    name      = "RecoveryDurationSeconds"
    namespace = local.phoenixops_metric_namespace
    value     = "$.details.duration_seconds"
    unit      = "Seconds"
  }
}
