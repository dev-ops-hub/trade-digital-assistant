variable "name_prefix" {
  type = string
}

variable "aws_region" {
  type = string
}

variable "aws_account_id" {
  type = string
}

variable "kms_logs_key_arn" {
  type = string
}

variable "ecs_cluster_name" {
  type = string
}

variable "ecs_service_name" {
  type = string
}

variable "alb_arn_suffix" {
  type = string
}

variable "rds_instance_identifier" {
  type = string
}

variable "rds_instance_arn" {
  type = string
}

variable "sns_alarm_topic_subscribers" {
  description = "Optional list of email addresses to subscribe to the alarm SNS topic. Left empty by default — wire a real on-call destination before relying on this in production."
  type        = list(string)
  default     = []
}

variable "tags" {
  type    = map(string)
  default = {}
}
