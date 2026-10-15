variable "name_prefix" {
  description = "Prefix applied to all resource names/tags in this module (e.g. \"tda-app-prod\")."
  type        = string
}

variable "vpc_cidr" {
  description = "CIDR block for the App VPC. Doc default: 10.40.0.0/16."
  type        = string
  default     = "10.40.0.0/16"
}

variable "azs" {
  description = "Two Availability Zones to spread subnets across."
  type        = list(string)
}

variable "ingress_subnet_cidrs" {
  description = "Ingress (ALB-only) subnet CIDRs, one per AZ."
  type        = list(string)
  default     = ["10.40.0.0/24", "10.40.16.0/24"]
}

variable "app_subnet_cidrs" {
  description = "App (ECS Fargate) subnet CIDRs, one per AZ."
  type        = list(string)
  default     = ["10.40.32.0/20", "10.40.48.0/20"]
}

variable "data_subnet_cidrs" {
  description = "Data (RDS + ElastiCache) subnet CIDRs, one per AZ."
  type        = list(string)
  default     = ["10.40.64.0/20", "10.40.80.0/20"]
}

variable "endpoints_subnet_cidrs" {
  description = "VPC interface-endpoints subnet CIDRs, one per AZ."
  type        = list(string)
  default     = ["10.40.4.0/24", "10.40.20.0/24"]
}

variable "tags" {
  type    = map(string)
  default = {}
}
