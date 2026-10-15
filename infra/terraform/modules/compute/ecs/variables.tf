variable "name_prefix" {
  type = string
}

variable "vpc_id" {
  type = string
}

variable "ingress_subnet_ids" {
  type = list(string)
}

variable "app_subnet_ids" {
  type = list(string)
}

variable "alb_security_group_id" {
  type = string
}

variable "app_security_group_id" {
  type = string
}

variable "acm_certificate_arn" {
  type = string
}

variable "ecr_repository_url" {
  type = string
}

variable "image_tag" {
  description = "Image tag to deploy. CI/CD updates this on each release."
  type        = string
  default     = "latest"
}

variable "container_port" {
  type    = number
  default = 8000
}

variable "task_cpu" {
  description = "Fargate task CPU units. Doc: 0.5 vCPU baseline => 512."
  type        = number
  default     = 512
}

variable "task_memory" {
  description = "Fargate task memory (MiB). Doc: 1GB baseline => 1024."
  type        = number
  default     = 1024
}

variable "desired_count" {
  description = "Baseline task count. Doc: 2 tasks baseline."
  type        = number
  default     = 2
}

variable "min_count" {
  type    = number
  default = 2
}

variable "max_count" {
  type    = number
  default = 20
}

variable "cpu_target_percent" {
  type    = number
  default = 60
}

variable "ecs_task_execution_role_arn" {
  type = string
}

variable "ecs_task_role_arn" {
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
  description = "Map of container env var name -> Secrets Manager secret ARN, injected at task launch."
  type        = map(string)
  default     = {}
}

variable "env_plain" {
  description = "Map of plain (non-secret) container env vars, e.g. REDIS endpoint, DB host."
  type        = map(string)
  default     = {}
}

variable "tags" {
  type    = map(string)
  default = {}
}
