locals {
  name_prefix = "${var.project_name}-${var.environment}"

  common_tags = {
    Project     = "PhoenixOps"
    Environment = var.environment
    ManagedBy   = "Terraform"
    Purpose     = "Self-Healing Web Infrastructure"
  }
}