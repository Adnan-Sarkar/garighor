variable "region" {
  description = "AWS region for all resources"
  type        = string
  default     = "ap-south-1"
}

variable "trainee_id" {
  description = "Trainee ID used in names and the Owner tag"
  type        = string
  default     = "30243"
}

variable "project" {
  description = "Project slug used in names and the Project tag"
  type        = string
  default     = "garighor"
}

variable "environment" {
  description = "Environment tag value"
  type        = string
  default     = "prod"
}

variable "cost_center" {
  description = "CostCenter tag value from the AWS guideline"
  type        = string
  default     = "bjit-academy-ysd6-devops-cloud-final-project"
}

variable "vpc_cidr" {
  description = "Address range of the VPC, as registered on the trainee VPC allocation sheet"
  type        = string
  default     = "10.15.0.0/16"
}

variable "public_subnet_cidr" {
  description = "Address range of the single public subnet"
  type        = string
  default     = "10.15.1.0/24"
}

variable "availability_zone" {
  description = "Zone of the public subnet; t3a.medium is offered here"
  type        = string
  default     = "ap-south-1a"
}

variable "alert_email" {
  description = "Email address that receives the platform alerts"
  type        = string

  validation {
    condition     = can(regex("^[^@ ]+@[^@ ]+\\.[^@ ]+$", var.alert_email)) && !endswith(var.alert_email, "@example.com")
    error_message = "Set a real alert email in terraform.tfvars."
  }
}
