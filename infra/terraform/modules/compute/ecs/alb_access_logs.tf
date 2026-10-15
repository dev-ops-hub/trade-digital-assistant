########################################################################
# ALB access-log S3 bucket. ALB access logs are an S3-only delivery
# mechanism (not CloudWatch Logs) — this is corrected from an earlier
# draft of this module set that mistakenly provisioned a CloudWatch Log
# Group for ALB access logs, which the ALB has no mechanism to write to.
#
# Lives in this module (not observability) because it must exist before
# aws_lb.this is created and is lifecycle-bound to that ALB — observability
# in turn consumes this module's cluster/service/ALB outputs, so placing
# the bucket there would create a circular module dependency.
#
# SSE-S3 (not SSE-KMS) is used because the ALB log-delivery service
# account cannot write to an SSE-KMS-encrypted bucket.
########################################################################

data "aws_elb_service_account" "this" {}

resource "aws_s3_bucket" "alb_access_logs" {
  bucket = "${var.name_prefix}-alb-logs-${data.aws_caller_identity.current.account_id}"
  tags   = var.tags
}

data "aws_caller_identity" "current" {}

resource "aws_s3_bucket_server_side_encryption_configuration" "alb_access_logs" {
  bucket = aws_s3_bucket.alb_access_logs.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_public_access_block" "alb_access_logs" {
  bucket                  = aws_s3_bucket.alb_access_logs.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_lifecycle_configuration" "alb_access_logs" {
  bucket = aws_s3_bucket.alb_access_logs.id

  rule {
    id     = "expire-after-90-days"
    status = "Enabled"
    expiration {
      days = 90
    }
  }
}

data "aws_iam_policy_document" "alb_access_logs_bucket" {
  statement {
    sid    = "AllowALBLogDelivery"
    effect = "Allow"
    principals {
      type        = "AWS"
      identifiers = [data.aws_elb_service_account.this.arn]
    }
    actions   = ["s3:PutObject"]
    resources = ["${aws_s3_bucket.alb_access_logs.arn}/*"]
  }
}

resource "aws_s3_bucket_policy" "alb_access_logs" {
  bucket = aws_s3_bucket.alb_access_logs.id
  policy = data.aws_iam_policy_document.alb_access_logs_bucket.json
}
