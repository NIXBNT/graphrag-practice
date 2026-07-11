output "state_bucket" { value = aws_s3_bucket.terraform.id }
output "state_kms_key_arn" { value = aws_kms_key.terraform.arn }
output "lock_table" { value = aws_dynamodb_table.terraform_locks.name }
output "github_deploy_role_arn" { value = aws_iam_role.github_deploy.arn }
output "aws_account_id" { value = data.aws_caller_identity.current.account_id }

