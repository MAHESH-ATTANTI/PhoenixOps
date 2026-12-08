# Control Server Security Group
resource "aws_security_group" "control" {
  name        = "${local.name_prefix}-control-sg"
  description = "Security group for PhoenixOps control server"
  vpc_id      = aws_vpc.main.id

  tags = {
    Name = "${local.name_prefix}-control-sg"
  }
}

# Web Server Security Group
resource "aws_security_group" "web" {
  name        = "${local.name_prefix}-web-sg"
  description = "Security group for PhoenixOps web servers"
  vpc_id      = aws_vpc.main.id

  tags = {
    Name = "${local.name_prefix}-web-sg"
  }
}

# Allow Puppet agents to communicate with Puppet Server
resource "aws_vpc_security_group_ingress_rule" "control_puppet" {
  security_group_id            = aws_security_group.control.id
  referenced_security_group_id = aws_security_group.web.id

  description = "Allow Puppet agent communication"
  ip_protocol = "tcp"
  from_port   = 8140
  to_port     = 8140
}

# Allow HTTP monitoring from the control server
resource "aws_vpc_security_group_ingress_rule" "web_http" {
  #checkov:skip=CKV_AWS_260:HTTP access is restricted to the control security group, not the public internet.
  security_group_id            = aws_security_group.web.id
  referenced_security_group_id = aws_security_group.control.id

  description = "Allow HTTP monitoring from control server"
  ip_protocol = "tcp"
  from_port   = 80
  to_port     = 80
}

# Allow outbound traffic from control server
resource "aws_vpc_security_group_egress_rule" "control_outbound" {
  security_group_id = aws_security_group.control.id

  description = "Allow outbound traffic"
  cidr_ipv4   = "0.0.0.0/0"
  ip_protocol = "-1"
}

# Allow outbound traffic from web servers
resource "aws_vpc_security_group_egress_rule" "web_outbound" {
  security_group_id = aws_security_group.web.id

  description = "Allow outbound traffic"
  cidr_ipv4   = "0.0.0.0/0"
  ip_protocol = "-1"
}
# Restrict the default VPC security group
resource "aws_default_security_group" "main" {
  vpc_id = aws_vpc.main.id

  ingress = []
  egress  = []

  tags = {
    Name = "${local.name_prefix}-default-restricted-sg"
  }
}

resource "aws_vpc_security_group_ingress_rule" "web_icmp" {
  security_group_id            = aws_security_group.web.id
  referenced_security_group_id = aws_security_group.control.id

  description = "Allow ICMP echo requests from Nagios control server"

  ip_protocol = "icmp"
  from_port   = 8
  to_port     = 0
}