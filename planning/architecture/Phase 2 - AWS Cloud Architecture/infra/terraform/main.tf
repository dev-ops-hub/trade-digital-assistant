########################################################################
# Root module — Trade Digital Assistant v2 hosted AWS architecture,
# PHASE 1 / REDUCED SCOPE.
#
# See README.md at the top of this directory for the full scope note.
# Short version: this builds the App VPC's "pink box" (App/Data tier)
# plus the bare-minimum "yellow box" networking glue needed to make it
# reachable (1 IGW, 2 plain NAT Gateways, 1 plain ALB). It does NOT
# build CloudFront, WAF, AWS Network Firewall, Transit Gateway, or the
# Management/Shared-Services VPC — all explicitly out of scope for this
# build per a negotiated scoping decision; see README.md.
########################################################################

locals {
  name_prefix = var.name_prefix
  common_tags = {
    Project = "trade-digital-assistant"
    Scope   = "v2-hosted-phase1"
  }
}

########################################
# Network — App VPC
########################################

module "vpc" {
  source = "./modules/network/vpc"

  name_prefix = local.name_prefix
  vpc_cidr    = var.vpc_cidr
  azs         = var.availability_zones
  tags        = local.common_tags
}

module "dns_acm" {
  source = "./modules/network/dns-acm"

  domain_name = var.domain_name
  tags        = local.common_tags
}

########################################
# Security — KMS, then Secrets/IAM
########################################

module "kms" {
  source = "./modules/security/kms"

  name_prefix    = local.name_prefix
  aws_account_id = var.aws_account_id
  aws_region     = var.aws_region
  tags           = local.common_tags
}

########################################
# Data tier — RDS (needs KMS, VPC data subnets/SG)
########################################

module "rds" {
  source = "./modules/data/rds"

  name_prefix             = local.name_prefix
  data_subnet_ids         = module.vpc.data_subnet_ids
  data_security_group_id  = module.vpc.data_security_group_id
  kms_key_arn             = module.kms.data_key_arn
  master_username         = var.rds_master_username
  instance_class          = var.rds_instance_class
  allocated_storage_gb    = var.rds_allocated_storage_gb
  tags                    = local.common_tags
}

module "elasticache" {
  source = "./modules/data/elasticache"

  name_prefix             = local.name_prefix
  data_subnet_ids         = module.vpc.data_subnet_ids
  data_security_group_id  = module.vpc.data_security_group_id
  kms_key_arn             = module.kms.data_key_arn
  node_type               = var.elasticache_node_type
  tags                    = local.common_tags
}

########################################
# ECR (needs KMS)
########################################

module "ecr" {
  source = "./modules/cicd/ecr"

  name_prefix = local.name_prefix
  kms_key_arn = module.kms.data_key_arn
  tags        = local.common_tags
}

########################################
# Secrets + IAM (needs KMS data key ARN + RDS's native secret ARN +
# ECR repo name + ECS cluster name — cluster name is a static,
# predictable string, not an output, to avoid a cycle with compute/ecs).
########################################

module "secrets_iam" {
  source = "./modules/security/secrets-iam"

  name_prefix          = local.name_prefix
  aws_account_id       = var.aws_account_id
  aws_region           = var.aws_region
  kms_data_key_arn     = module.kms.data_key_arn
  rds_secret_arn       = module.rds.master_user_secret_arn
  openrouter_api_key   = var.openrouter_api_key
  massive_api_key      = var.massive_api_key
  jwt_signing_key      = var.jwt_signing_key
  github_oidc_org      = var.github_oidc_org
  github_oidc_repo     = var.github_oidc_repo
  ecr_repository_name  = module.ecr.repository_name
  ecs_cluster_name     = "${local.name_prefix}-cluster"
  tags                 = local.common_tags
}

########################################
# Compute — ECS Fargate app service + ALB
########################################

module "ecs" {
  source = "./modules/compute/ecs"

  name_prefix            = local.name_prefix
  vpc_id                 = module.vpc.vpc_id
  ingress_subnet_ids     = module.vpc.ingress_subnet_ids
  app_subnet_ids         = module.vpc.app_subnet_ids
  alb_security_group_id  = module.vpc.alb_security_group_id
  app_security_group_id  = module.vpc.app_security_group_id
  acm_certificate_arn    = module.dns_acm.certificate_arn
  ecr_repository_url     = module.ecr.repository_url
  image_tag              = var.app_image_tag
  task_cpu               = var.fargate_app_cpu
  task_memory            = var.fargate_app_memory
  desired_count          = var.fargate_app_desired_count
  min_count              = var.fargate_app_min_count
  max_count              = var.fargate_app_max_count
  ecs_task_execution_role_arn = module.secrets_iam.ecs_task_execution_role_arn
  ecs_task_role_arn           = module.secrets_iam.ecs_task_role_arn
  kms_logs_key_arn       = module.kms.logs_key_arn
  aws_region             = var.aws_region

  env_secrets = {
    OPENROUTER_API_KEY  = module.secrets_iam.openrouter_secret_arn
    MASSIVE_API_KEY     = module.secrets_iam.massive_secret_arn
    JWT_SIGNING_KEY     = module.secrets_iam.jwt_signing_key_secret_arn
    DB_CREDENTIALS_JSON = module.rds.master_user_secret_arn
    REDIS_AUTH_TOKEN    = module.elasticache.auth_token_secret_arn
  }

  env_plain = {
    DB_HOST    = module.rds.address
    DB_PORT    = tostring(module.rds.port)
    REDIS_HOST = module.elasticache.primary_endpoint_address
    REDIS_PORT = tostring(module.elasticache.port)
  }

  tags = local.common_tags
}

# Alias Route 53 record pointing the app domain at the ALB.
resource "aws_route53_record" "app" {
  zone_id = module.dns_acm.zone_id
  name    = var.domain_name
  type    = "A"

  alias {
    name                   = module.ecs.alb_dns_name
    zone_id                = module.ecs.alb_zone_id
    evaluate_target_health = true
  }
}

########################################
# CI/CD migration runner — inside the App VPC's App subnet, dedicated SG
########################################

module "migration_runner" {
  source = "./modules/cicd/migration-runner"

  name_prefix                    = local.name_prefix
  vpc_id                         = module.vpc.vpc_id
  app_subnet_ids                 = module.vpc.app_subnet_ids
  data_security_group_id         = module.vpc.data_security_group_id
  endpoints_security_group_id    = module.vpc.endpoints_security_group_id
  ecr_repository_url             = module.ecr.repository_url
  image_tag                      = var.app_image_tag
  task_cpu                       = var.fargate_migration_runner_cpu
  task_memory                    = var.fargate_migration_runner_memory
  ecs_task_execution_role_arn    = module.secrets_iam.ecs_task_execution_role_arn
  migration_runner_task_role_arn = module.secrets_iam.migration_runner_task_role_arn
  kms_logs_key_arn               = module.kms.logs_key_arn
  aws_region                     = var.aws_region

  env_secrets = {
    DB_CREDENTIALS_JSON = module.rds.master_user_secret_arn
  }

  env_plain = {
    DB_HOST = module.rds.address
    DB_PORT = tostring(module.rds.port)
  }

  tags = local.common_tags
}

########################################
# Observability — CloudWatch, CloudTrail, GuardDuty, Backup
########################################

module "observability" {
  source = "./modules/observability"

  name_prefix              = local.name_prefix
  aws_region               = var.aws_region
  aws_account_id           = var.aws_account_id
  kms_logs_key_arn         = module.kms.logs_key_arn
  ecs_cluster_name         = module.ecs.cluster_name
  ecs_service_name         = module.ecs.service_name
  alb_arn_suffix           = module.ecs.alb_arn_suffix
  rds_instance_identifier  = module.rds.db_instance_identifier
  rds_instance_arn         = module.rds.db_instance_arn
  sns_alarm_topic_subscribers = var.sns_alarm_topic_subscribers
  tags                     = local.common_tags
}
