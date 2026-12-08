
resource "aws_iam_role_policy" "control_discovery" {
  name = "${local.name_prefix}-control-discovery"
  role = aws_iam_role.control.name

  policy = jsonencode({
    Version = "2012-10-17"

    Statement = [
      {
        Sid      = "DiscoverWebInstances"
        Effect   = "Allow"
        Action   = ["ec2:DescribeInstances"]
        Resource = "*"

        Condition = {
          StringEquals = {
            "aws:RequestedRegion" = var.aws_region
          }
        }
      }
    ]
  })
}
