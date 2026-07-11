resource "aws_cognito_user_pool" "main" {
  name                     = local.name
  username_attributes      = ["email"]
  auto_verified_attributes = ["email"]
  mfa_configuration        = "OPTIONAL"

  software_token_mfa_configuration { enabled = true }

  admin_create_user_config {
    allow_admin_create_user_only = true
  }

  password_policy {
    minimum_length                   = 14
    require_lowercase                = true
    require_numbers                  = true
    require_symbols                  = true
    require_uppercase                = true
    temporary_password_validity_days = 2
  }

  user_attribute_update_settings {
    attributes_require_verification_before_update = ["email"]
  }

  schema {
    name                = "tenant_id"
    attribute_data_type = "String"
    mutable             = true
    required            = false
    string_attribute_constraints {
      min_length = 1
      max_length = 128
    }
  }

  schema {
    name                = "global_admin"
    attribute_data_type = "Boolean"
    mutable             = true
    required            = false
  }

  schema {
    name                = "app_user_id"
    attribute_data_type = "String"
    mutable             = false
    required            = false
    string_attribute_constraints {
      min_length = 1
      max_length = 128
    }
  }

  user_pool_add_ons {
    advanced_security_mode = "ENFORCED"
  }
}

resource "aws_cognito_user_pool_domain" "main" {
  domain       = "${local.name}-${data.aws_caller_identity.current.account_id}"
  user_pool_id = aws_cognito_user_pool.main.id
}

resource "aws_cognito_user_pool_client" "web" {
  name                                 = "${local.name}-web"
  user_pool_id                         = aws_cognito_user_pool.main.id
  generate_secret                      = false
  allowed_oauth_flows_user_pool_client = true
  allowed_oauth_flows                  = ["code"]
  allowed_oauth_scopes                 = ["openid", "email", "profile"]
  supported_identity_providers         = ["COGNITO"]
  callback_urls                        = ["https://${aws_cloudfront_distribution.main.domain_name}/auth/callback"]
  logout_urls                          = ["https://${aws_cloudfront_distribution.main.domain_name}/"]
  prevent_user_existence_errors        = "ENABLED"
  enable_token_revocation              = true
  access_token_validity                = 15
  id_token_validity                    = 15
  refresh_token_validity               = 1
  token_validity_units {
    access_token  = "minutes"
    id_token      = "minutes"
    refresh_token = "days"
  }
}

resource "aws_cognito_resource_server" "api" {
  identifier   = "https://${local.name}.internal/api"
  name         = "${local.name}-api"
  user_pool_id = aws_cognito_user_pool.main.id

  scope {
    scope_name        = "access"
    scope_description = "Access the governed evidence API"
  }
}

resource "random_password" "poc_assessor" {
  length           = 24
  special          = true
  override_special = "!#%+,-.:=?@_"
}

resource "aws_cognito_user" "poc_assessor" {
  user_pool_id       = aws_cognito_user_pool.main.id
  username           = "assessor.poc@example.invalid"
  message_action     = "SUPPRESS"
  temporary_password = random_password.poc_assessor.result
  attributes = {
    email          = "assessor.poc@example.invalid"
    email_verified = true
    # The AWS provider uses schema names without the `custom:` token prefix;
    # Cognito emits these attributes in ID tokens with that prefix.
    tenant_id    = "tenant-demo"
    app_user_id  = "assessor-demo"
    global_admin = "false"
  }
  lifecycle {
    ignore_changes = [temporary_password]
  }
}

resource "aws_secretsmanager_secret" "poc_assessor_login" {
  name                    = "${local.name}/poc-assessor-login"
  description             = "One-time POC assessor login; rotate through Cognito after first sign-in."
  kms_key_id              = aws_kms_key.application.arn
  recovery_window_in_days = 7
}

resource "aws_secretsmanager_secret_version" "poc_assessor_login" {
  secret_id = aws_secretsmanager_secret.poc_assessor_login.id
  secret_string = jsonencode({
    username           = aws_cognito_user.poc_assessor.username
    temporary_password = random_password.poc_assessor.result
    app_user_id        = "assessor-demo"
    tenant_id          = "tenant-demo"
  })
}

resource "random_password" "poc_global_admin" {
  length           = 24
  special          = true
  override_special = "!#%+,-.:=?@_"
}

resource "aws_cognito_user" "poc_global_admin" {
  user_pool_id       = aws_cognito_user_pool.main.id
  username           = "operator.poc@example.invalid"
  message_action     = "SUPPRESS"
  temporary_password = random_password.poc_global_admin.result
  attributes = {
    email          = "operator.poc@example.invalid"
    email_verified = true
    global_admin   = "true"
    app_user_id    = "operator-demo"
  }
  lifecycle {
    ignore_changes = [temporary_password]
  }
}

resource "aws_secretsmanager_secret" "poc_global_admin_login" {
  name                    = "${local.name}/poc-global-admin-login"
  description             = "One-time global ADMIN POC login; rotate through Cognito after first sign-in."
  kms_key_id              = aws_kms_key.application.arn
  recovery_window_in_days = 7
}

resource "aws_secretsmanager_secret_version" "poc_global_admin_login" {
  secret_id = aws_secretsmanager_secret.poc_global_admin_login.id
  secret_string = jsonencode({
    username           = aws_cognito_user.poc_global_admin.username
    temporary_password = random_password.poc_global_admin.result
    app_user_id        = "operator-demo"
    global_admin       = true
  })
}
