locals {
  name                    = "${var.project_name}-${var.environment}"
  effective_web_image_tag = var.web_image_tag == "" ? var.image_tag : var.web_image_tag
  tags = {
    Project     = var.project_name
    Environment = var.environment
    ManagedBy   = "terraform"
    DataClass   = "mock-non-production"
    CostCentre  = var.cost_centre
    Owner       = var.owner
  }

  deployment_metadata = {
    APP_COMMIT              = var.app_commit
    INFRASTRUCTURE_REVISION = var.infrastructure_revision
    CORPUS_RELEASE          = var.corpus_release
    SCHEMA_VERSION          = var.schema_version
    DEPLOYMENT_ACTOR        = var.deployment_actor
  }
}
