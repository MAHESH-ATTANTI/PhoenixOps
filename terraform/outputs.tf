# VPC ID
output "vpc_id" {
  description = "PhoenixOps VPC ID"
  value       = aws_vpc.main.id
}

# Public subnet ID
output "public_subnet_id" {
  description = "PhoenixOps public subnet ID"
  value       = aws_subnet.public.id
}

# Selected Ubuntu AMI
output "ubuntu_ami_id" {
  description = "Selected Ubuntu AMI ID"
  value       = data.aws_ami.ubuntu.id
}

# Control server information
output "control_instance_id" {
  description = "Control server EC2 instance ID"
  value       = aws_instance.control.id
}

output "control_public_ip" {
  description = "Control server public IP address"
  value       = aws_instance.control.public_ip
}

output "control_private_ip" {
  description = "Control server private IP address"
  value       = aws_instance.control.private_ip
}

# Web server information
output "web_instance_ids" {
  description = "Web server EC2 instance IDs"
  value       = aws_instance.web[*].id
}

output "web_public_ips" {
  description = "Web server public IP addresses"
  value       = aws_instance.web[*].public_ip
}

output "web_private_ips" {
  description = "Web server private IP addresses"
  value       = aws_instance.web[*].private_ip
}