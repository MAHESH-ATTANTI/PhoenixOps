
# ============================================================
# PhoenixOps - Observability IAM Permissions
# Phase 11: Least-Privilege CloudWatch and SNS Access
# ============================================================

resource "aws_iam_role_policy" "control_observability" {
  name = "${local.name_prefix}-control-observability"
  role = aws_iam_role.control.name

  policy = jsonencode({
    Version = "2012-10-17"

    Statement = [
      {
        Sid    = "DiscoverLogGroups"
        Effect = "Allow"

        Action = [
          "logs:DescribeLogGroups"
        ]

        Resource = "*"

        Condition = {
          StringEquals = {
            "aws:RequestedRegion" = var.aws_region
          }
        }
      },
      {
        Sid    = "DescribePhoenixOpsLogStreams"
        Effect = "Allow"

        Action = [
          "logs:DescribeLogStreams"
        ]

        Resource = [
          "${aws_cloudwatch_log_group.incidents.arn}:*",
          "${aws_cloudwatch_log_group.nagios.arn}:*",
          "${aws_cloudwatch_log_group.remediation.arn}:*"
        ]
      },
      {
        Sid    = "WritePhoenixOpsLogs"
        Effect = "Allow"

        Action = [
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ]

        Resource = [
          "${aws_cloudwatch_log_group.incidents.arn}:log-stream:*",
          "${aws_cloudwatch_log_group.nagios.arn}:log-stream:*",
          "${aws_cloudwatch_log_group.remediation.arn}:log-stream:*"
        ]
      },
      {
        Sid    = "PublishPhoenixOpsAlerts"
        Effect = "Allow"

        Action = [
          "sns:Publish"
        ]

        Resource = aws_sns_topic.alerts.arn
      }
    ]
  })
}
