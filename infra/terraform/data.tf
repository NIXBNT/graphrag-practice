resource "random_password" "database" {
  length  = 32
  special = false
}

resource "random_password" "admin_context" {
  length  = 64
  special = false
}

resource "aws_db_subnet_group" "main" {
  name       = local.name
  subnet_ids = aws_subnet.private[*].id
}

resource "aws_db_parameter_group" "postgres" {
  name   = "${local.name}-postgres16"
  family = "postgres16"
  parameter {
    name         = "rds.force_ssl"
    value        = "1"
    apply_method = "pending-reboot"
  }
}

resource "aws_db_instance" "postgres" {
  identifier             = local.name
  engine                 = "postgres"
  engine_version         = "16.14"
  instance_class         = var.db_instance_class
  allocated_storage      = var.db_allocated_storage
  max_allocated_storage  = 100
  storage_type           = "gp3"
  storage_encrypted      = true
  kms_key_id             = aws_kms_key.application.arn
  db_name                = "governed_evidence"
  username               = "governed"
  password               = random_password.database.result
  port                   = 5432
  db_subnet_group_name   = aws_db_subnet_group.main.name
  parameter_group_name   = aws_db_parameter_group.postgres.name
  vpc_security_group_ids = [aws_security_group.database.id]
  publicly_accessible    = false
  multi_az               = false
  # The target AWS free-plan account permits one day of automated retention.
  # Manual snapshots and governed S3 archives cover longer recovery exercises.
  backup_retention_period      = 1
  backup_window                = "16:00-17:00"
  maintenance_window           = "sun:17:00-sun:18:00"
  auto_minor_version_upgrade   = true
  deletion_protection          = var.enable_deletion_protection
  skip_final_snapshot          = !var.enable_deletion_protection
  final_snapshot_identifier    = var.enable_deletion_protection ? "${local.name}-final" : null
  copy_tags_to_snapshot        = true
  performance_insights_enabled = false
}

resource "aws_secretsmanager_secret" "database" {
  name                    = "${local.name}/database"
  kms_key_id              = aws_kms_key.application.arn
  recovery_window_in_days = 7
}

resource "aws_secretsmanager_secret_version" "database" {
  secret_id = aws_secretsmanager_secret.database.id
  secret_string = jsonencode({
    username = aws_db_instance.postgres.username
    password = random_password.database.result
    host     = aws_db_instance.postgres.address
    port     = aws_db_instance.postgres.port
    database = aws_db_instance.postgres.db_name
    url      = "postgresql+psycopg://${aws_db_instance.postgres.username}:${random_password.database.result}@${aws_db_instance.postgres.address}:${aws_db_instance.postgres.port}/${aws_db_instance.postgres.db_name}?sslmode=require"
  })
}

resource "aws_secretsmanager_secret" "admin_context" {
  name                    = "${local.name}/admin-context-signing"
  description             = "Server-only signing key for short-lived global ADMIN tenant contexts."
  kms_key_id              = aws_kms_key.application.arn
  recovery_window_in_days = 7
}

resource "aws_secretsmanager_secret_version" "admin_context" {
  secret_id     = aws_secretsmanager_secret.admin_context.id
  secret_string = random_password.admin_context.result
}

resource "aws_secretsmanager_secret" "openai" {
  name                    = "${local.name}/openai"
  description             = "Populate manually only when llm_provider=openai; never output the value."
  kms_key_id              = aws_kms_key.application.arn
  recovery_window_in_days = 7
}

resource "aws_secretsmanager_secret" "neo4j" {
  name                    = "${local.name}/neo4j-aura"
  description             = "Optional Aura URI/username/password JSON; Aura bootstrap is external."
  kms_key_id              = aws_kms_key.application.arn
  recovery_window_in_days = 7
}

resource "aws_sqs_queue" "dead_letter" {
  name                       = "${local.name}-dlq"
  message_retention_seconds  = 1209600
  kms_master_key_id          = aws_kms_key.application.arn
  visibility_timeout_seconds = 300
}

resource "aws_sqs_queue" "jobs" {
  name                       = "${local.name}-jobs"
  visibility_timeout_seconds = 300
  message_retention_seconds  = 1209600
  receive_wait_time_seconds  = 20
  kms_master_key_id          = aws_kms_key.application.arn
  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.dead_letter.arn
    maxReceiveCount     = 5
  })
}

resource "aws_sqs_queue_redrive_allow_policy" "dead_letter" {
  queue_url = aws_sqs_queue.dead_letter.id
  redrive_allow_policy = jsonencode({
    redrivePermission = "byQueue"
    sourceQueueArns   = [aws_sqs_queue.jobs.arn]
  })
}
