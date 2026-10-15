output "alb_dns_name" {
  description = "ALB DNS name (plain ALB — no CloudFront in front of it in this phase)."
  value       = module.ecs.alb_dns_name
}

output "app_url" {
  description = "Public URL for the hosted app, once Route 53 propagates."
  value       = "https://${var.domain_name}"
}

output "route53_name_servers" {
  description = "Delegate your domain's NS records to these if the zone was just created."
  value       = module.dns_acm.name_servers
}

output "ecr_repository_url" {
  value = module.ecr.repository_url
}

output "ecs_cluster_name" {
  value = module.ecs.cluster_name
}

output "ecs_service_name" {
  value = module.ecs.service_name
}

output "rds_endpoint" {
  value = module.rds.endpoint
}

output "rds_master_user_secret_arn" {
  description = "Secrets Manager secret ARN holding RDS master credentials (RDS-managed, auto-rotated)."
  value       = module.rds.master_user_secret_arn
}

output "elasticache_primary_endpoint" {
  value = module.elasticache.primary_endpoint_address
}

output "migration_runner_task_definition_arn" {
  description = "Pass this to `aws ecs run-task` from CI/CD."
  value       = module.migration_runner.task_definition_arn
}

output "migration_runner_security_group_id" {
  value = module.migration_runner.security_group_id
}

output "migration_runner_subnet_ids" {
  description = "Pass these with --network-configuration in the CI/CD `ecs run-task` invocation."
  value       = module.migration_runner.subnet_ids
}

output "github_deploy_role_arn" {
  description = "Role ARN for GitHub Actions to assume via OIDC (configure as AWS_ROLE_TO_ASSUME in the workflow)."
  value       = module.secrets_iam.github_deploy_role_arn
}

output "cloudwatch_dashboard_name" {
  value = module.observability.dashboard_name
}

output "cloudtrail_arn" {
  value = module.observability.cloudtrail_arn
}

output "backup_plan_id" {
  value = module.observability.backup_plan_id
}
