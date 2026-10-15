########################################################################
# RDS PostgreSQL 16, Multi-AZ — R15.
#
# Omission note (per explicit scoping decision): the drawio revision-3
# "NEW" read replica (bom.md R15b) is NOT built here. The markdown spec's
# resource inventory (R1-R35) does not include it, and bom.md's own Gap
# Q14 flags it as "added purely to match reference-diagram granularity,
# not NFR-driven" and recommends dropping it absent a confirmed
# read-heavy/reporting workload. This module builds the Multi-AZ
# primary/standby only.
#
# Credential management: uses RDS's native "manage_master_user_password"
# feature (manage_master_user_password = true) rather than this module
# hand-rolling a Secrets Manager secret + rotation Lambda. RDS creates
# and owns the Secrets Manager secret and its rotation automatically —
# this satisfies R17's "rotation enabled for the RDS credential secret"
# requirement using an AWS-native mechanism instead of a hand-built one.
########################################################################

resource "aws_db_subnet_group" "this" {
  name       = "${var.name_prefix}-rds-subnet-group"
  subnet_ids = var.data_subnet_ids
  tags       = var.tags
}

resource "aws_db_instance" "this" {
  identifier     = "${var.name_prefix}-postgres"
  engine         = "postgres"
  engine_version = var.engine_version

  instance_class    = var.instance_class
  allocated_storage = var.allocated_storage_gb
  storage_type      = "gp3"
  storage_encrypted = true
  kms_key_id        = var.kms_key_arn

  db_subnet_group_name   = aws_db_subnet_group.this.name
  vpc_security_group_ids = [var.data_security_group_id]

  multi_az = true

  username                   = var.master_username
  manage_master_user_password = true
  master_user_secret_kms_key_id = var.kms_key_arn

  backup_retention_period = var.backup_retention_days
  backup_window           = "17:00-18:00" # UTC — off-peak for ap-southeast-1 daytime
  maintenance_window      = "sun:18:30-sun:19:30"

  deletion_protection       = true
  skip_final_snapshot       = false
  final_snapshot_identifier = "${var.name_prefix}-postgres-final"

  auto_minor_version_upgrade = true

  tags = merge(var.tags, { Name = "${var.name_prefix}-postgres" })
}
