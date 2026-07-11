output "application_url" {
  description = "CloudFront-only HTTPS application endpoint."
  value       = "https://${aws_cloudfront_distribution.main.domain_name}"
}

output "health_url" {
  value = "https://${aws_cloudfront_distribution.main.domain_name}/healthz"
}

output "ecr_repository_urls" {
  value = {
    api    = aws_ecr_repository.api.repository_url
    worker = aws_ecr_repository.worker.repository_url
    web    = aws_ecr_repository.web.repository_url
  }
}

output "ecs_cluster_name" { value = aws_ecs_cluster.main.name }
output "artifact_bucket" { value = aws_s3_bucket.artifacts.id }
output "archive_bucket" { value = aws_s3_bucket.archive.id }
output "job_queue_url" { value = aws_sqs_queue.jobs.url }
output "dead_letter_queue_url" { value = aws_sqs_queue.dead_letter.url }
output "cognito_user_pool_id" { value = aws_cognito_user_pool.main.id }
output "cognito_client_id" { value = aws_cognito_user_pool_client.web.id }
output "cognito_hosted_ui_domain" {
  value = "https://${aws_cognito_user_pool_domain.main.domain}.auth.${var.aws_region}.amazoncognito.com"
}
output "database_secret_arn" { value = aws_secretsmanager_secret.database.arn }
output "openai_secret_arn" { value = aws_secretsmanager_secret.openai.arn }
output "neo4j_secret_arn" { value = aws_secretsmanager_secret.neo4j.arn }
output "alarm_topic_arn" { value = aws_sns_topic.alarms.arn }
