# Terraform / OpenTofu Reference

OpenTofu is a drop-in-syntax fork of Terraform (post-license-change); everything here applies to both unless noted. Default to whichever the project already uses.

## Provider & Backend Config

```hcl
terraform {
  required_version = ">= 1.7"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
  backend "s3" {
    bucket         = "my-tfstate"
    key            = "prod/network/terraform.tfstate"
    region         = "us-east-1"
    dynamodb_table = "tf-lock"
    encrypt        = true
  }
}

provider "aws" {
  region = var.region
  default_tags {
    tags = { ManagedBy = "terraform", Environment = var.environment }
  }
}
```

Pin provider versions with `~>` (allow patch/minor, not major) and commit the `.terraform.lock.hcl` file — it pins the exact provider build, same role as a dependency lockfile.

## Module Structure

```
modules/
  vpc/
    main.tf       # resources
    variables.tf  # inputs, with type + description + validation
    outputs.tf    # what other modules/roots consume
    README.md
environments/
  staging/
    main.tf       # calls modules/vpc with staging values
    backend.tf    # staging's own state backend config
  prod/
    main.tf       # calls the SAME module source/version, prod values
    backend.tf
```

```hcl
module "vpc" {
  source  = "../../modules/vpc"
  version = "1.4.0"   # if sourced from a registry; for local/git sources, pin a tag/ref instead
  cidr_block  = var.cidr_block
  environment = var.environment
}
```

## `for_each` vs `count`

Prefer `for_each` over `count` for anything keyed by a stable identifier (a map of subnet-name → CIDR): `count` indexes by position, so removing an item from the middle of a list shifts every subsequent resource's index and triggers spurious destroy/recreate. `for_each` only touches the actual removed key.

```hcl
# Fragile: removing "b" shifts "c"'s index, forcing a replace
resource "aws_subnet" "s" {
  count = length(var.subnets)
  cidr_block = var.subnets[count.index]
}

# Stable: removing "b" only destroys "b"'s resource
resource "aws_subnet" "s" {
  for_each   = var.subnets   # map(string), keyed by name
  cidr_block = each.value
}
```

## Variable Validation

```hcl
variable "environment" {
  type = string
  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "environment must be dev, staging, or prod."
  }
}
```

Catches a typo'd environment name at `plan` time instead of mid-apply or, worse, after provisioning the wrong resources.

## Workspaces vs. Directory-per-Environment

Terraform workspaces (`terraform workspace new staging`) share one backend config and module source but isolate state per workspace — convenient, but all workspaces must use identical variable *structure* (just different values), and a mistaken `terraform workspace select` before an apply is a common blast-radius accident. Directory-per-environment (shown above) is more explicit and harder to apply-to-the-wrong-environment by accident; prefer it for anything with meaningfully different prod safeguards (approval requirements, `prevent_destroy`).

## Import & State Surgery

```bash
# Bring an existing, manually-created resource under Terraform management
terraform import aws_s3_bucket.logs my-existing-bucket-name

# Move a resource within state without destroying/recreating it (e.g. after a refactor)
terraform state mv aws_instance.old aws_instance.new

# Remove a resource from state without destroying the real infrastructure
# (e.g. ownership is moving to another tool/team)
terraform state rm aws_instance.transferred
```

Always run `terraform plan` immediately after any `state` surgery command before the next real apply — confirm the plan shows no unintended changes resulting from the state edit.

## Common Mistakes

| Mistake | Fix |
|---|---|
| `count` on a list that items get removed from mid-list | `for_each` keyed by a stable identifier |
| No provider version constraint | Pin with `~>` and commit the lock file |
| One workspace set for environments with different safety requirements | Directory-per-environment, explicit about which has `prevent_destroy` |
| `terraform apply` without reviewing `plan` output | Always read the plan, especially the destroy/replace list |
