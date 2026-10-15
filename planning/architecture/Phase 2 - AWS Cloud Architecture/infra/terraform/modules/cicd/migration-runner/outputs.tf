output "task_definition_arn" {
  value = aws_ecs_task_definition.migration_runner.arn
}

output "task_definition_family" {
  value = aws_ecs_task_definition.migration_runner.family
}

output "security_group_id" {
  value = aws_security_group.migration_runner.id
}

output "subnet_ids" {
  description = "Pass these (and the security_group_id) in the `aws ecs run-task --network-configuration` CI/CD invocation."
  value       = var.app_subnet_ids
}
