terraform {
  backend "s3" {
    bucket       = "trainee-30243-garighor-s3-iac-state"
    key          = "bootstrap/terraform.tfstate"
    region       = "ap-south-1"
    encrypt      = true
    use_lockfile = true
  }
}
