terraform {
  required_version = ">= 1.10.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
    # Packs the uptime check (monitoring.tf) into a zip for Lambda
    archive = {
      source  = "hashicorp/archive"
      version = "~> 2.7"
    }
  }
}
