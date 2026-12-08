# PhoenixOps Control Server
resource "aws_instance" "control" {
  ami           = data.aws_ami.ubuntu.id
  instance_type = var.control_instance_type
  ebs_optimized = true
  lifecycle {
    prevent_destroy = true
    ignore_changes  = [user_data]
  }

  subnet_id = aws_subnet.public.id

  vpc_security_group_ids = [
    aws_security_group.control.id
  ]

  iam_instance_profile = aws_iam_instance_profile.control.name

  associate_public_ip_address = true

  # Encrypted root storage
  root_block_device {
    volume_type           = "gp3"
    volume_size           = var.control_volume_size
    encrypted             = true
    delete_on_termination = true
  }

  # Require secure instance metadata access
  metadata_options {
    http_endpoint = "enabled"
    http_tokens   = "required"
  }

  user_data = <<-EOF
    #!/bin/bash
    hostnamectl set-hostname phoenixops-control
  EOF

  tags = {
    Name = "${local.name_prefix}-control"
    Role = "control"
  }

  volume_tags = {
    Name = "${local.name_prefix}-control-root"
  }

  depends_on = [
    aws_route.public_internet,
    aws_route_table_association.public,
    aws_iam_role_policy_attachment.control_ssm
  ]
}
# PhoenixOps Web Servers
resource "aws_instance" "web" {
  count = var.web_instance_count

  ami           = data.aws_ami.ubuntu.id
  instance_type = var.web_instance_type
  ebs_optimized = true
  lifecycle {
    prevent_destroy = true
    ignore_changes  = [user_data]
  }

  credit_specification {
    cpu_credits = "standard"
  }

  subnet_id = aws_subnet.public.id

  vpc_security_group_ids = [
    aws_security_group.web.id
  ]

  iam_instance_profile = aws_iam_instance_profile.web.name

  associate_public_ip_address = true

  # Encrypted root storage
  root_block_device {
    volume_type           = "gp3"
    volume_size           = var.web_volume_size
    encrypted             = true
    delete_on_termination = true
  }

  # Require secure instance metadata access
  metadata_options {
    http_endpoint = "enabled"
    http_tokens   = "required"
  }

  user_data = <<-EOF
    #!/bin/bash
    hostnamectl set-hostname phoenixops-web-${count.index + 1}
  EOF

  tags = {
    Name = "${local.name_prefix}-web-${count.index + 1}"
    Role = "web"
  }

  volume_tags = {
    Name = "${local.name_prefix}-web-${count.index + 1}-root"
  }

  depends_on = [
    aws_route.public_internet,
    aws_route_table_association.public,
    aws_iam_role_policy_attachment.web_ssm
  ]
}