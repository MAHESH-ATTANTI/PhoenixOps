variable "project_name" {
  description = "Name of the project"
  type        = string
  default     = "phoenixops"
}

variable "environment" {
  description = "Deployment environment"
  type        = string
  default     = "dev"
}

variable "aws_region" {
  description = "AWS region for infrastructure deployment"
  type        = string
  default     = "ap-southeast-2"
}

variable "aws_profile" {
  description = "AWS CLI authentication profile"
  type        = string
  default     = "phoenixops"
}

variable "vpc_cidr" {
  description = "CIDR block for the PhoenixOps VPC"
  type        = string
  default     = "10.0.0.0/16"
}

variable "public_subnet_cidr" {
  description = "CIDR block for the public subnet"
  type        = string
  default     = "10.0.1.0/24"
}

variable "control_instance_type" {
  description = "EC2 instance type for the control server"
  type        = string
  default     = "m7i-flex.large"
}

variable "web_instance_type" {
  description = "EC2 instance type for web servers"
  type        = string
  default     = "t3.micro"
}

variable "web_instance_count" {
  description = "Number of web servers"
  type        = number
  default     = 1

  validation {
    condition     = contains([1, 2], var.web_instance_count)
    error_message = "Web server count must be 1 or 2."
  }
}

variable "control_volume_size" {
  description = "Control server root volume size in GiB"
  type        = number
  default     = 30
}

variable "web_volume_size" {
  description = "Web server root volume size in GiB"
  type        = number
  default     = 10
}
variable "availability_zone" {
  description = "Availability Zone for PhoenixOps infrastructure"
  type        = string
  default     = "ap-southeast-2a"
}