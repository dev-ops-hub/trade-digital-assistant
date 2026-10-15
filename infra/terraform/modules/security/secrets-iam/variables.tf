variable "name_prefix" {
  type = string
}

variable "aws_account_id" {
  type = string
}

variable "aws_region" {
  type = string
}

variable "openrouter_api_key" {
  description = "OpenRouter API key. Required, no default — never hardcode."
  type        = string
  sensitive   = true
}

variable "massive_api_key" {
  description = "Massive (market data) API key. Required, no default — never hardcode."
  type        = string
  sensitive   = true
}

variable "jwt_signing_key" {
  description = "App-level JWT signing key material. Required, no default — never hardcode. Generate out-of-band (e.g. openssl rand -base64 64) and pass in via a secure tfvars/CI secret, not committed to source."
  type        = string
  sensitive   = true
}

variable "github_oidc_org" {
  description = "GitHub org that owns the deploying repo (for the OIDC trust policy)."
  type        = string
}

variable "github_oidc_repo" {
  description = "GitHub repo name (without org) that is allowed to assume the deploy role."
  type        = string
}

variable "ecr_repository_name" {
  description = "Name of the ECR repository the GitHub Actions deploy role may push to. Taken as a name (not an output ARN) deliberately, to avoid a module dependency cycle between this module and compute/cicd modules that themselves need IAM role ARNs from this module; the ARN is reconstructed deterministically."
  type        = string
}

variable "ecs_cluster_name" {
  description = "Name of the ECS cluster the GitHub Actions deploy role may update services / run tasks on. See ecr_repository_name note on why this is a name, not an ARN output."
  type        = string
}

variable "kms_data_key_arn" {
  description = "KMS CMK ARN (from the security/kms module) used to encrypt Secrets Manager secret values."
  type        = string
}

variable "rds_secret_arn" {
  description = "ARN of the Secrets Manager secret holding RDS master credentials (created by RDS's native manage_master_user_password feature in the data/rds module). Passed in rather than created here to avoid a dependency cycle (data/rds needs the KMS key from this module; this module needs the RDS secret ARN for IAM policies)."
  type        = string
}

variable "tags" {
  type    = map(string)
  default = {}
}
