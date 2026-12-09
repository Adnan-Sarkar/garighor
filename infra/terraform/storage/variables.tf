variable "region" {
  description = "AWS region for all project resources"
  type        = string
  default     = "ap-south-1"
}

variable "trainee_id" {
  description = "Trainee number used in names and the Owner tag"
  type        = string
  default     = "30243"
}

variable "project" {
  description = "Project slug used in names and the Project tag"
  type        = string
  default     = "garighor"
}

variable "environment" {
  description = "Value of the Environment tag"
  type        = string
  default     = "prod"
}

variable "cost_center" {
  description = "Value of the CostCenter tag"
  type        = string
  default     = "bjit-academy-ysd6-devops-cloud-final-project"
}

variable "services" {
  description = "Parts that get their own container image and ECR repository"
  type        = set(string)
  default     = ["users-api", "spaces-api", "sessions-api", "billing-api", "notifier-worker", "web", "postgres", "redis", "mailpit"]
}

variable "images_to_keep" {
  description = "Number of most recent images kept in each ECR repository"
  type        = number
  default     = 10
}
