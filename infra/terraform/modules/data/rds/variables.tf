variable "name_prefix" {
  type = string
}

variable "data_subnet_ids" {
  type = list(string)
}

variable "data_security_group_id" {
  type = string
}

variable "kms_key_arn" {
  description = "KMS CMK ARN used to encrypt the RDS instance storage and the native-managed master-password secret."
  type        = string
}

variable "master_username" {
  type    = string
  default = "tda_admin"
}

variable "instance_class" {
  type    = string
  default = "db.t4g.medium"
}

variable "allocated_storage_gb" {
  type    = number
  default = 100
}

variable "engine_version" {
  description = "PostgreSQL major/minor version. Doc specifies Postgres 16."
  type        = string
  default     = "16"
}

variable "backup_retention_days" {
  description = "Native RDS automated-backup retention, independent of/in addition to the AWS Backup plan (observability module)."
  type        = number
  default     = 7
}

variable "tags" {
  type    = map(string)
  default = {}
}
