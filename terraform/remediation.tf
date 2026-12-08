# Dedicated SSM document for Puppet remediation
resource "aws_ssm_document" "puppet_remediation" {
  name            = "PhoenixOps-PuppetRemediation"
  document_type   = "Command"
  document_format = "JSON"

  content = jsonencode({
    schemaVersion = "2.2"
    description   = "Restore PhoenixOps web server desired state"

    mainSteps = [
      {
        action = "aws:runShellScript"
        name   = "restoreDesiredState"

        inputs = {
          timeoutSeconds = "180"

          runCommand = [
            "#!/bin/sh",
            "rc=0",
            "/opt/puppetlabs/bin/puppet agent --test --detailed-exitcodes || rc=$?",
            "case \"$rc\" in",
            "  0) echo 'PHOENIXOPS: Desired state already satisfied'; exit 0 ;;",
            "  2) echo 'PHOENIXOPS: Desired state restored'; exit 0 ;;",
            "  *) echo \"PHOENIXOPS: Remediation failed ($rc)\"; exit \"$rc\" ;;",
            "esac"
          ]
        }
      }
    ]
  })
}

# Restricted remediation permissions
resource "aws_iam_role_policy" "control_remediation" {
  name = "phoenixops-control-remediation"
  role = aws_iam_role.control.name

  policy = jsonencode({
    Version = "2012-10-17"

    Statement = [
      {
        Sid    = "ExecuteApprovedRemediationDocument"
        Effect = "Allow"
        Action = [
          "ssm:SendCommand"
        ]
        Resource = [
          aws_ssm_document.puppet_remediation.arn
        ]
      },
      {
        Sid    = "RemediateAuthorizedWebInstances"
        Effect = "Allow"
        Action = [
          "ssm:SendCommand"
        ]
        Resource = [
          for instance in aws_instance.web : instance.arn
        ]
      },
      {
        Sid    = "ReadRemediationResults"
        Effect = "Allow"
        Action = [
          "ssm:GetCommandInvocation"
        ]
        Resource = "*"
      }
    ]
  })
}