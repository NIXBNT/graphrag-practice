variable "aws_region" {
  description = "Australian AWS region used by this POC."
  type        = string
  default     = "ap-southeast-2"

  validation {
    condition     = var.aws_region == "ap-southeast-2"
    error_message = "The reference POC is intentionally pinned to ap-southeast-2."
  }
}

variable "aws_profile" {
  description = "Named local SSO/temporary AWS CLI profile. Never use static keys."
  type        = string
  default     = null
  nullable    = true
}

variable "project_name" {
  type    = string
  default = "governed-evidence"
}

variable "environment" {
  type    = string
  default = "poc"
}

variable "cost_centre" {
  type    = string
  default = "governed-evidence-poc"
}

variable "state_bucket_name" {
  description = "Globally unique Terraform state bucket name."
  type        = string
}

variable "lock_table_name" {
  type    = string
  default = "governed-evidence-poc-terraform-locks"
}

variable "github_repository" {
  description = "GitHub repository in owner/name form."
  type        = string
}

variable "github_environment" {
  description = "Protected GitHub Environment allowed to assume the deploy role."
  type        = string
  default     = "poc"
}

