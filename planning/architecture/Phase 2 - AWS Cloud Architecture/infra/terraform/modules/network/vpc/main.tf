########################################################################
# App VPC — reduced "phase 1" scope.
#
# Tiers built: Ingress (ALB only), App (ECS Fargate), Data (RDS/ElastiCache),
# Endpoints (VPC interface endpoints). No Firewall-tier subnet exists because
# AWS Network Firewall is explicitly out of scope for this build (see root
# README). NAT Gateways are therefore plain NAT Gateways placed in the
# Ingress subnets (the only tier with a direct IGW route), not co-located
# with any firewall endpoint.
########################################################################

resource "aws_vpc" "this" {
  cidr_block           = var.vpc_cidr
  enable_dns_support   = true
  enable_dns_hostnames = true

  tags = merge(var.tags, {
    Name = "${var.name_prefix}-vpc"
  })
}

resource "aws_internet_gateway" "this" {
  vpc_id = aws_vpc.this.id

  tags = merge(var.tags, {
    Name = "${var.name_prefix}-igw"
  })
}

########################################
# Subnets
########################################

resource "aws_subnet" "ingress" {
  count                   = 2
  vpc_id                  = aws_vpc.this.id
  cidr_block              = var.ingress_subnet_cidrs[count.index]
  availability_zone       = var.azs[count.index]
  map_public_ip_on_launch = false

  tags = merge(var.tags, {
    Name = "${var.name_prefix}-ingress-${var.azs[count.index]}"
    Tier = "ingress"
  })
}

resource "aws_subnet" "app" {
  count             = 2
  vpc_id            = aws_vpc.this.id
  cidr_block        = var.app_subnet_cidrs[count.index]
  availability_zone = var.azs[count.index]

  tags = merge(var.tags, {
    Name = "${var.name_prefix}-app-${var.azs[count.index]}"
    Tier = "private-app"
  })
}

resource "aws_subnet" "data" {
  count             = 2
  vpc_id            = aws_vpc.this.id
  cidr_block        = var.data_subnet_cidrs[count.index]
  availability_zone = var.azs[count.index]

  tags = merge(var.tags, {
    Name = "${var.name_prefix}-data-${var.azs[count.index]}"
    Tier = "private-data"
  })
}

resource "aws_subnet" "endpoints" {
  count             = 2
  vpc_id            = aws_vpc.this.id
  cidr_block        = var.endpoints_subnet_cidrs[count.index]
  availability_zone = var.azs[count.index]

  tags = merge(var.tags, {
    Name = "${var.name_prefix}-endpoints-${var.azs[count.index]}"
    Tier = "endpoints"
  })
}

########################################
# NAT Gateways (plain — one per AZ, in the Ingress subnets)
########################################

resource "aws_eip" "nat" {
  count  = 2
  domain = "vpc"

  tags = merge(var.tags, {
    Name = "${var.name_prefix}-nat-eip-${var.azs[count.index]}"
  })
}

resource "aws_nat_gateway" "this" {
  count         = 2
  allocation_id = aws_eip.nat[count.index].id
  subnet_id     = aws_subnet.ingress[count.index].id

  tags = merge(var.tags, {
    Name = "${var.name_prefix}-nat-${var.azs[count.index]}"
  })

  depends_on = [aws_internet_gateway.this]
}

########################################
# Route tables
########################################

# Ingress: default route to IGW. Hosts ALB ENIs + NAT Gateways only.
resource "aws_route_table" "ingress" {
  vpc_id = aws_vpc.this.id

  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.this.id
  }

  tags = merge(var.tags, {
    Name = "${var.name_prefix}-rt-ingress"
  })
}

resource "aws_route_table_association" "ingress" {
  count          = 2
  subnet_id      = aws_subnet.ingress[count.index].id
  route_table_id = aws_route_table.ingress.id
}

# App: one route table per AZ, default route to that AZ's NAT Gateway.
resource "aws_route_table" "app" {
  count  = 2
  vpc_id = aws_vpc.this.id

  route {
    cidr_block     = "0.0.0.0/0"
    nat_gateway_id = aws_nat_gateway.this[count.index].id
  }

  tags = merge(var.tags, {
    Name = "${var.name_prefix}-rt-app-${var.azs[count.index]}"
  })
}

resource "aws_route_table_association" "app" {
  count          = 2
  subnet_id      = aws_subnet.app[count.index].id
  route_table_id = aws_route_table.app[count.index].id
}

# Data: no internet route at all — local VPC route only (implicit).
resource "aws_route_table" "data" {
  vpc_id = aws_vpc.this.id

  tags = merge(var.tags, {
    Name = "${var.name_prefix}-rt-data"
  })
}

resource "aws_route_table_association" "data" {
  count          = 2
  subnet_id      = aws_subnet.data[count.index].id
  route_table_id = aws_route_table.data.id
}

# Endpoints: local VPC route only.
resource "aws_route_table" "endpoints" {
  vpc_id = aws_vpc.this.id

  tags = merge(var.tags, {
    Name = "${var.name_prefix}-rt-endpoints"
  })
}

resource "aws_route_table_association" "endpoints" {
  count          = 2
  subnet_id      = aws_subnet.endpoints[count.index].id
  route_table_id = aws_route_table.endpoints.id
}

########################################
# S3 Gateway Endpoint — attached to App, Data and Endpoints route tables
# (free, keeps ECR-layer/log/backup traffic off the NAT path).
########################################

resource "aws_vpc_endpoint" "s3" {
  vpc_id            = aws_vpc.this.id
  service_name      = "com.amazonaws.${data.aws_region.current.name}.s3"
  vpc_endpoint_type = "Gateway"

  route_table_ids = concat(
    aws_route_table.app[*].id,
    [aws_route_table.data.id, aws_route_table.endpoints.id],
  )

  tags = merge(var.tags, {
    Name = "${var.name_prefix}-s3-gw-endpoint"
  })
}

data "aws_region" "current" {}

########################################
# Security groups
########################################

resource "aws_security_group" "alb" {
  name        = "${var.name_prefix}-alb-sg"
  description = "ALB security group — allows 443 from the internet"
  vpc_id      = aws_vpc.this.id

  ingress {
    description = "HTTPS from internet"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    description = "To app tier"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = merge(var.tags, { Name = "${var.name_prefix}-alb-sg" })
}

resource "aws_security_group" "app" {
  name        = "${var.name_prefix}-app-sg"
  description = "ECS Fargate app tier — inbound only from ALB SG on 8000"
  vpc_id      = aws_vpc.this.id

  ingress {
    description     = "From ALB on 8000"
    from_port        = 8000
    to_port          = 8000
    protocol         = "tcp"
    security_groups  = [aws_security_group.alb.id]
  }

  egress {
    description = "All egress (NAT-routed)"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = merge(var.tags, { Name = "${var.name_prefix}-app-sg" })
}

resource "aws_security_group" "data" {
  name        = "${var.name_prefix}-data-sg"
  description = "RDS + ElastiCache — inbound only from App SG and the migration-runner SG"
  vpc_id      = aws_vpc.this.id

  ingress {
    description     = "Postgres from app tier"
    from_port       = 5432
    to_port         = 5432
    protocol        = "tcp"
    security_groups = [aws_security_group.app.id]
  }

  ingress {
    description     = "Redis from app tier"
    from_port       = 6379
    to_port         = 6379
    protocol        = "tcp"
    security_groups = [aws_security_group.app.id]
  }

  egress {
    description = "No egress needed from data tier"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = merge(var.tags, { Name = "${var.name_prefix}-data-sg" })
}

resource "aws_security_group" "endpoints" {
  name        = "${var.name_prefix}-endpoints-sg"
  description = "VPC interface endpoints — inbound 443 from App SG and migration-runner SG"
  vpc_id      = aws_vpc.this.id

  ingress {
    description     = "HTTPS from app tier"
    from_port       = 443
    to_port         = 443
    protocol        = "tcp"
    security_groups = [aws_security_group.app.id]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = merge(var.tags, { Name = "${var.name_prefix}-endpoints-sg" })
}

########################################
# VPC Interface Endpoints
########################################

locals {
  interface_endpoint_services = [
    "ecr.api",
    "ecr.dkr",
    "secretsmanager",
    "logs",
    "ssm",
    "ssmmessages",
    "ec2messages",
    "kms",
  ]
}

resource "aws_vpc_endpoint" "interface" {
  for_each = toset(local.interface_endpoint_services)

  vpc_id              = aws_vpc.this.id
  service_name        = "com.amazonaws.${data.aws_region.current.name}.${each.value}"
  vpc_endpoint_type   = "Interface"
  subnet_ids          = aws_subnet.endpoints[*].id
  security_group_ids  = [aws_security_group.endpoints.id]
  private_dns_enabled = true

  tags = merge(var.tags, {
    Name = "${var.name_prefix}-vpce-${each.value}"
  })
}
