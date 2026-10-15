########################################################################
# Required inputs — NO default. Terraform fails plan/apply if any of
# these are unset. Never guess/hardcode a real-looking value for these.
########################################################################

variable "aws_account_id" {
  description = "AWS account ID this is deployed into. Required."
  type        = string
}

variable "domain_name" {
  description = "Public domain name for the hosted app (Route 53 hosted zone + ACM cert). Required."
  type        = string
}

variable "openrouter_api_key" {
  description = "OpenRouter API key, stored in Secrets Manager. Required, sensitive, no default."
  type        = string
  sensitive   = true
}

variable "massive_api_key" {
  description = "Massive (market data) API key, stored in Secrets Manager. Required, sensitive, no default."
  type        = string
  sensitive   = true
}

variable "jwt_signing_key" {
  description = <<-EOT
    App-level JWT signing key material, stored in Secrets Manager.
    Required, sensitive, no default. Generate out-of-band, e.g.:
      openssl rand -base64 64
    and pass via a secrets-managed tfvars file or CI/CD secret store —
    never commit a real value to source control.
  EOT
  type      = string
  sensitive = true
}

variable "github_oidc_org" {
  description = "GitHub organization/user that owns the deploying repo (for the GitHub Actions OIDC trust policy). Required."
  type        = string
}

variable "github_oidc_repo" {
  description = "GitHub repository name (without the org prefix) allowed to assume the deploy role via OIDC. Required."
  type        = string
}

########################################################################
# Sized inputs with sane defaults per the architecture doc's R-numbers.
########################################################################

variable "aws_region" {
  description = "AWS region. Doc default: ap-southeast-1."
  type        = string
  default     = "ap-southeast-1"
}

variable "availability_zones" {
  description = "Two AZs to deploy across. Doc default: ap-southeast-1a/1b."
  type        = list(string)
  default     = ["ap-southeast-1a", "ap-southeast-1b"]
}

variable "name_prefix" {
  description = "Prefix applied to all resource names/tags."
  type        = string
  default     = "tda-app-prod"
}

variable "vpc_cidr" {
  type    = string
  default = "10.40.0.0/16"
}

variable "rds_instance_class" {
  type    = string
  default = "db.t4g.medium"
}

variable "rds_allocated_storage_gb" {
  type    = number
  default = 100
}

variable "rds_master_username" {
  type    = string
  default = "tda_admin"
}

variable "elasticache_node_type" {
  type    = string
  default = "cache.t4g.small"
}

variable "fargate_app_cpu" {
  description = "App task CPU units. Doc: 0.5 vCPU baseline."
  type        = number
  default     = 512
}

variable "fargate_app_memory" {
  description = "App task memory (MiB). Doc: 1GB baseline."
  type        = number
  default     = 1024
}

variable "fargate_app_desired_count" {
  type    = number
  default = 2
}

variable "fargate_app_min_count" {
  type    = number
  default = 2
}

variable "fargate_app_max_count" {
  type    = number
  default = 20
}

variable "fargate_migration_runner_cpu" {
  description = "Migration-runner task CPU units. Doc: 0.25 vCPU."
  type        = number
  default     = 256
}

variable "fargate_migration_runner_memory" {
  description = "Migration-runner task memory (MiB). Doc: 0.5GB."
  type        = number
  default     = 512
}

variable "app_image_tag" {
  description = "Image tag to deploy for the combined app task. CI/CD updates this per release."
  type        = string
  default     = "latest"
}

variable "sns_alarm_topic_subscribers" {
  description = "Optional list of email addresses for CloudWatch alarm notifications."
  type        = list(string)
  default     = []
}
