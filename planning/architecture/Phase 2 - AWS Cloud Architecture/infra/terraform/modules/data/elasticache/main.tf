########################################################################
# ElastiCache for Redis 7 — R16. 2-node replication group (1 primary +
# 1 replica) across the 2 AZs, Multi-AZ automatic failover.
#
# Judgment call: the doc's traffic matrix (F5) says Redis auth uses "a
# Redis AUTH token from Secrets Manager", but R17's explicit 4-secret
# list (RDS, OpenRouter, Massive, JWT) does not name a Redis-auth
# secret. This module creates a 5th secret for the AUTH token to honor
# F5's literal requirement (in-transit auth, not just TLS) without
# overriding R17's enumerated list — flagged in the root README's
# judgment-call list.
########################################################################

resource "aws_elasticache_subnet_group" "this" {
  name       = "${var.name_prefix}-redis-subnet-group"
  subnet_ids = var.data_subnet_ids
}

resource "random_password" "redis_auth_token" {
  length  = 32
  special = false # ElastiCache AUTH tokens disallow some special characters
}

resource "aws_secretsmanager_secret" "redis_auth_token" {
  name       = "${var.name_prefix}/elasticache/auth-token"
  kms_key_id = var.kms_key_arn
  tags       = var.tags
}

resource "aws_secretsmanager_secret_version" "redis_auth_token" {
  secret_id     = aws_secretsmanager_secret.redis_auth_token.id
  secret_string = random_password.redis_auth_token.result
}

resource "aws_elasticache_replication_group" "this" {
  replication_group_id = "${var.name_prefix}-redis"
  description           = "Shared price-tick / session cache for the app tier"

  engine         = "redis"
  engine_version = var.engine_version
  node_type      = var.node_type

  num_cache_clusters = 2
  automatic_failover_enabled = true
  multi_az_enabled           = true

  subnet_group_name = aws_elasticache_subnet_group.this.name
  security_group_ids = [var.data_security_group_id]

  at_rest_encryption_enabled = true
  kms_key_id                 = var.kms_key_arn
  transit_encryption_enabled = true
  auth_token                 = random_password.redis_auth_token.result

  auto_minor_version_upgrade = true

  tags = merge(var.tags, { Name = "${var.name_prefix}-redis" })
}
