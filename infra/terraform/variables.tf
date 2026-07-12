variable "aws_region" {
  type    = string
  default = "ap-southeast-2"
  validation {
    condition     = var.aws_region == "ap-southeast-2"
    error_message = "The reference deployment is pinned to ap-southeast-2."
  }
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
variable "owner" {
  type    = string
  default = "platform-team"
}
variable "vpc_cidr" {
  type    = string
  default = "10.42.0.0/16"
}
variable "db_instance_class" {
  type    = string
  default = "db.t4g.micro"
}
variable "db_allocated_storage" {
  type    = number
  default = 20
}
variable "monthly_budget_usd" {
  type    = number
  default = 250
}
variable "budget_alert_emails" {
  type    = list(string)
  default = []
}
variable "alarm_email" {
  type    = string
  default = ""
}
variable "image_tag" {
  type    = string
  default = "bootstrap"
}
variable "web_image_tag" {
  description = "Optional separately configured web image tag; falls back to image_tag."
  type        = string
  default     = ""
}
variable "app_commit" {
  type    = string
  default = "unknown"
}
variable "infrastructure_revision" {
  type    = string
  default = "unknown"
}
variable "corpus_release" {
  type    = string
  default = "2026.07.1"
}
variable "schema_version" {
  type    = string
  default = "1"
}
variable "deployment_actor" {
  type    = string
  default = "unknown"
}
variable "api_desired_count" {
  type    = number
  default = 1
}
variable "web_desired_count" {
  type    = number
  default = 1
}
variable "worker_desired_count" {
  type    = number
  default = 1
}
variable "graph_backend" {
  type    = string
  default = "postgres"
  validation {
    condition     = contains(["postgres", "neo4j"], var.graph_backend)
    error_message = "graph_backend must be postgres or neo4j."
  }
}
variable "llm_provider" {
  type    = string
  default = "bedrock"
  validation {
    condition     = contains(["fake", "openai", "bedrock"], var.llm_provider)
    error_message = "llm_provider must be fake, openai, or bedrock."
  }
}
variable "bedrock_text_model_id" {
  type    = string
  default = "au.anthropic.claude-sonnet-4-5-20250929-v1:0"
}
variable "bedrock_embedding_model_id" {
  type    = string
  default = "amazon.titan-embed-text-v2:0"
}
variable "enable_deletion_protection" {
  type    = bool
  default = false
}
