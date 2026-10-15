########################################################################
# CI/CD migration runner — on-demand ECS Fargate task (not a standing
# service), launched by `ecs run-task` from CI/CD to run
# `alembic upgrade head` against RDS.
#
# Explicit deviation from the markdown doc's ADR-5/R27-R33 and the
# drawio's separate Mgmt VPC/Transit Gateway: per the user's decision,
# this task runs inside the App VPC's own App subnet, with its own
# dedicated, tightly-scoped security group — no inbound, outbound only
# to the Data-tier SG on 5432 plus the Endpoints-subnet PrivateLink SG
# and the (SG-rule-free) S3 Gateway Endpoint. No Mgmt VPC, no TGW.
########################################################################

resource "aws_security_group" "migration_runner" {
  name        = "${var.name_prefix}-migration-runner-sg"
  description = "CI/CD migration runner — no inbound; outbound only to Data SG (5432) and Endpoints SG (443)"
  vpc_id      = var.vpc_id

  egress {
    description     = "Postgres to Data tier"
    from_port        = 5432
    to_port          = 5432
    protocol         = "tcp"
    security_groups  = [var.data_security_group_id]
  }

  egress {
    description     = "PrivateLink (ECR, Secrets Manager, CloudWatch Logs)"
    from_port        = 443
    to_port          = 443
    protocol         = "tcp"
    security_groups  = [var.endpoints_security_group_id]
  }

  tags = merge(var.tags, { Name = "${var.name_prefix}-migration-runner-sg" })
}

# Allow the Data-tier SG to receive inbound 5432 from the migration-runner
# SG. The data-tier SG itself is defined in network/vpc, so this rule is
# attached from here as a separate aws_security_group_rule to avoid a
# circular module dependency.
resource "aws_security_group_rule" "data_allow_migration_runner" {
  type                     = "ingress"
  from_port                = 5432
  to_port                  = 5432
  protocol                 = "tcp"
  security_group_id        = var.data_security_group_id
  source_security_group_id = aws_security_group.migration_runner.id
  description               = "Postgres from the CI/CD migration runner"
}

resource "aws_security_group_rule" "endpoints_allow_migration_runner" {
  type                     = "ingress"
  from_port                = 443
  to_port                  = 443
  protocol                 = "tcp"
  security_group_id        = var.endpoints_security_group_id
  source_security_group_id = aws_security_group.migration_runner.id
  description               = "PrivateLink from the CI/CD migration runner"
}

resource "aws_cloudwatch_log_group" "migration_runner" {
  name              = "/${var.name_prefix}/migration-runner"
  retention_in_days = var.log_retention_days
  kms_key_id        = var.kms_logs_key_arn
  tags              = var.tags
}

resource "aws_ecs_task_definition" "migration_runner" {
  family                   = "${var.name_prefix}-migration-runner"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = var.task_cpu
  memory                   = var.task_memory
  execution_role_arn       = var.ecs_task_execution_role_arn
  task_role_arn            = var.migration_runner_task_role_arn

  container_definitions = jsonencode([
    {
      name      = "migration-runner"
      image     = "${var.ecr_repository_url}:${var.image_tag}"
      essential = true
      command   = var.migration_command
      environment = [
        for k, v in var.env_plain : { name = k, value = v }
      ]
      secrets = [
        for k, arn in var.env_secrets : { name = k, valueFrom = arn }
      ]
      logConfiguration = {
        logDriver = "awslogs"
        options = {
          "awslogs-group"         = aws_cloudwatch_log_group.migration_runner.name
          "awslogs-region"        = var.aws_region
          "awslogs-stream-prefix" = "migration-runner"
        }
      }
    }
  ])

  tags = var.tags
}
