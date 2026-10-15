terraform {
  required_version = ">= 1.5.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
    tls = {
      source  = "hashicorp/tls"
      version = "~> 4.0"
    }
  }

  # Remote backend with locking is required before any real apply (see
  # infrastructure-as-code skill: "remote backend with locking from the
  # first commit"). Left unconfigured here deliberately — this is a
  # code-generation deliverable with no AWS credentials/backend bucket
  # provisioned in this sandbox. Before the first real apply, configure
  # e.g.:
  #
  # backend "s3" {
  #   bucket         = "<your-tfstate-bucket>"
  #   key            = "trade-digital-assistant/v2/terraform.tfstate"
  #   region         = "ap-southeast-1"
  #   dynamodb_table = "<your-tflock-table>"
  #   encrypt        = true
  # }
}

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Project   = "trade-digital-assistant"
      Scope     = "v2-hosted-phase1"
      ManagedBy = "terraform"
    }
  }
}
