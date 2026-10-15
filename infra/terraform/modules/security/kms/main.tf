########################################################################
# KMS — two CMKs per the doc's "1-2 CMKs" sizing (R18):
#   1. data-tier key: RDS, ElastiCache, Secrets Manager, S3
#   2. logs key: CloudWatch Logs (CWL requires its own key policy shape)
# A single shared CMK would also satisfy R18 ("1-2 CMKs") — splitting in
# two here is a judgment call to keep CloudWatch Logs' key policy
# (which needs a logs.<region>.amazonaws.com principal grant) isolated
# from the data-tier key's policy. See root README judgment-call list.
########################################################################

resource "aws_kms_key" "data" {
  description             = "${var.name_prefix} CMK — RDS/ElastiCache/Secrets Manager/S3"
  deletion_window_in_days = 30
  enable_key_rotation     = true

  tags = merge(var.tags, { Name = "${var.name_prefix}-kms-data" })
}

resource "aws_kms_alias" "data" {
  name          = "alias/${var.name_prefix}-data"
  target_key_id = aws_kms_key.data.key_id
}

resource "aws_kms_key" "logs" {
  description             = "${var.name_prefix} CMK — CloudWatch Logs"
  deletion_window_in_days = 30
  enable_key_rotation     = true

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid       = "EnableRootAccountPermissions"
        Effect    = "Allow"
        Principal = { AWS = "arn:aws:iam::${var.aws_account_id}:root" }
        Action    = "kms:*"
        Resource  = "*"
      },
      {
        Sid    = "AllowCloudWatchLogs"
        Effect = "Allow"
        Principal = {
          Service = "logs.${var.aws_region}.amazonaws.com"
        }
        Action = [
          "kms:Encrypt*",
          "kms:Decrypt*",
          "kms:ReEncrypt*",
          "kms:GenerateDataKey*",
          "kms:Describe*",
        ]
        Resource = "*"
        Condition = {
          ArnLike = {
            "kms:EncryptionContext:aws:logs:arn" = "arn:aws:logs:${var.aws_region}:${var.aws_account_id}:*"
          }
        }
      },
    ]
  })

  tags = merge(var.tags, { Name = "${var.name_prefix}-kms-logs" })
}

resource "aws_kms_alias" "logs" {
  name          = "alias/${var.name_prefix}-logs"
  target_key_id = aws_kms_key.logs.key_id
}
