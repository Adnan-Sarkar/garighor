provider "aws" {
  region = var.region

  default_tags {
    tags = {
      Owner       = "trainee-${var.trainee_id}"
      Project     = var.project
      Environment = var.environment
      CostCenter  = var.cost_center
    }
  }
}
