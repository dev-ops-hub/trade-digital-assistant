variable "name_prefix" {
  type = string
}

variable "vpc_id" {
  type = string
}

variable "app_subnet_ids" {
  description = "Deployed inside the App VPC's own App subnet per the explicit user decision — no separate Mgmt VPC, no TGW."
  type        = list(string)
}

variable "data_security_group_id" {
  description = "Data-tier SG ID; the migration-runner SG's egress rule on 5432 targets this SG."
  type        = string
}

variable "endpoints_security_group_id" {
  description = "VPC interface-endpoints SG ID; the migration-runner SG's egress rule on 443 targets this SG (ECR/Secrets Manager/CloudWatch Logs pulls via PrivateLink). S3 Gateway Endpoint traffic needs no SG rule — it is a route-table/prefix-list mechanism, not an ENI."
  type        = string
}

variable "ecr_repository_url" {
  type = string
}

variable "image_tag" {
  type    = string
  default = "latest"
}

variable "migration_command" {
  description = "Container command override to run the migration, e.g. [\"alembic\", \"upgrade\", \"head\"]."
  type        = list(string)
  default     = ["alembic", "upgrade", "head"]
}

variable "task_cpu" {
  type    = number
  default = 256
}

variable "task_memory" {
  type    = number
  default = 512
}

variable "ecs_task_execution_role_arn" {
  type = string
}

variable "migration_runner_task_role_arn" {
  type = string
}

variable "kms_logs_key_arn" {
  description = "KMS key used to encrypt this module's own CloudWatch log group."
  type        = string
}

variable "log_retention_days" {
  type    = number
  default = 30
}

variable "aws_region" {
  type = string
}

variable "env_secrets" {
  description = "Map of container env var name -> Secrets Manager secret ARN (expected: just the RDS credential secret)."
  type        = map(string)
  default     = {}
}

variable "env_plain" {
  type    = map(string)
  default = {}
}

variable "tags" {
  type    = map(string)
  default = {}
}
