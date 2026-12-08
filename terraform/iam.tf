# Allow EC2 instances to assume IAM roles
data "aws_iam_policy_document" "ec2_assume_role" {
  statement {
    effect  = "Allow"
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["ec2.amazonaws.com"]
    }
  }
}
# Control Server IAM Role
resource "aws_iam_role" "control" {
  name = "${local.name_prefix}-control-role"

  assume_role_policy = data.aws_iam_policy_document.ec2_assume_role.json
}

# Attach SSM permissions
resource "aws_iam_role_policy_attachment" "control_ssm" {
  role       = aws_iam_role.control.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore"
}

# Control Server Instance Profile
resource "aws_iam_instance_profile" "control" {
  name = "${local.name_prefix}-control-profile"
  role = aws_iam_role.control.name
}
# Web Server IAM Role
resource "aws_iam_role" "web" {
  name = "${local.name_prefix}-web-role"

  assume_role_policy = data.aws_iam_policy_document.ec2_assume_role.json
}

# Attach SSM permissions
resource "aws_iam_role_policy_attachment" "web_ssm" {
  role       = aws_iam_role.web.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore"
}

# Web Server Instance Profile
resource "aws_iam_instance_profile" "web" {
  name = "${local.name_prefix}-web-profile"
  role = aws_iam_role.web.name
}