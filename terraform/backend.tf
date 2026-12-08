terraform {
  backend "s3" {
    bucket       = "phoenixops-tfstate-886472606636"
    key          = "dev/terraform.tfstate"
    region       = "ap-southeast-2"
    encrypt      = true
    use_lockfile = true
  }
}