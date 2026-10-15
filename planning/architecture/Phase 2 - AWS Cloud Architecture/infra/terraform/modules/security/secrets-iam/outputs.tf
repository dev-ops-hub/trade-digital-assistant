output "openrouter_secret_arn" {
  value = aws_secretsmanager_secret.openrouter_api_key.arn
}

output "massive_secret_arn" {
  value = aws_secretsmanager_secret.massive_api_key.arn
}

output "jwt_signing_key_secret_arn" {
  value = aws_secretsmanager_secret.jwt_signing_key.arn
}

output "ecs_task_execution_role_arn" {
  value = aws_iam_role.ecs_task_execution.arn
}

output "ecs_task_role_arn" {
  value = aws_iam_role.ecs_task.arn
}

output "migration_runner_task_role_arn" {
  value = aws_iam_role.migration_runner_task.arn
}

output "github_deploy_role_arn" {
  value = aws_iam_role.github_deploy.arn
}
