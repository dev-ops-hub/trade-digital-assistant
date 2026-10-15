########################################################################
# Secrets Manager — R17: RDS master credentials (rotation enabled),
# OpenRouter API key, Massive API key, JWT signing key.
#
# Judgment call: RDS's own native "managed master password" feature
# (aws_db_instance.manage_master_user_password = true, wired in the
# data/rds module) is used for the RDS credential secret + its rotation,
# rather than this module hand-building a Secrets Manager secret and a
# bespoke/SAR-sourced rotation Lambda. That native integration creates
# and auto-rotates the Secrets Manager secret for you and is the current
# AWS-recommended path — it avoids this module having to pin a rotation
# Lambda's SAR application ARN (a value that would otherwise have to be
# guessed/verified against AWS's SAR listing, which this sandbox cannot
# reach to confirm). See the data/rds module and root README.
########################################################################

resource "aws_secretsmanager_secret" "openrouter_api_key" {
  name       = "${var.name_prefix}/app/openrouter-api-key"
  kms_key_id = var.kms_data_key_arn
  tags       = var.tags
}

resource "aws_secretsmanager_secret_version" "openrouter_api_key" {
  secret_id     = aws_secretsmanager_secret.openrouter_api_key.id
  secret_string = var.openrouter_api_key
}

resource "aws_secretsmanager_secret" "massive_api_key" {
  name       = "${var.name_prefix}/app/massive-api-key"
  kms_key_id = var.kms_data_key_arn
  tags       = var.tags
}

resource "aws_secretsmanager_secret_version" "massive_api_key" {
  secret_id     = aws_secretsmanager_secret.massive_api_key.id
  secret_string = var.massive_api_key
}

resource "aws_secretsmanager_secret" "jwt_signing_key" {
  name       = "${var.name_prefix}/app/jwt-signing-key"
  kms_key_id = var.kms_data_key_arn
  tags       = var.tags
}

resource "aws_secretsmanager_secret_version" "jwt_signing_key" {
  secret_id     = aws_secretsmanager_secret.jwt_signing_key.id
  secret_string = var.jwt_signing_key
}
