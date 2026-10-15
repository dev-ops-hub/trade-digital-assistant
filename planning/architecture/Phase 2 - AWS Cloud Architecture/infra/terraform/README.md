# Trade Digital Assistant — v2 Hosted AWS Infrastructure (Phase 1)

This Terraform builds a **deliberately reduced subset** of the architecture
described in `planning/v2-architecture/aws-hosted-architecture.md` and
`planning/v2-architecture/bom.md` — a "pink box + minimal networking glue"
phase 1, not the full two-VPC/Transit-Gateway/edge-tier design those
documents describe. This scoping was negotiated explicitly with the user;
see the task brief for the full negotiation. Do not expand this build's
scope without the same explicit sign-off.

## What this builds

- **App VPC** (`10.40.0.0/16`, 2 AZs): Ingress subnets (ALB only), App
  subnets (ECS Fargate), Data subnets (RDS + ElastiCache), Endpoints
  subnets (VPC interface endpoints: `ecr.api`, `ecr.dkr`, `secretsmanager`,
  `logs`, `ssm`, `ssmmessages`, `ec2messages`, `kms`), S3 Gateway Endpoint.
- **Minimal networking glue**: 1 Internet Gateway, 2 plain NAT Gateways
  (one per AZ, in the Ingress subnets — not co-located with any firewall,
  since Network Firewall is excluded), 1 plain Application Load Balancer
  terminating HTTPS via an ACM certificate (no WAF, no CloudFront).
- **ECS Fargate**: 1 cluster, 1 service running the combined
  Next.js+FastAPI task, 2 tasks baseline (0.5 vCPU/1GB), autoscaling 2–20
  on CPU>60% and ALB request count per target.
- **RDS PostgreSQL 16, Multi-AZ** (`db.t4g.medium`, 100GB gp3). No read
  replica — see "Deliberate omissions" below.
- **ElastiCache for Redis 7**, 2-node replication group across the 2 AZs
  (`cache.t4g.small`), TLS in transit, AUTH token in Secrets Manager.
- **Secrets Manager**: RDS master credentials (via RDS's native
  `manage_master_user_password`, auto-rotated), OpenRouter API key,
  Massive API key, JWT signing key, Redis AUTH token.
- **KMS**: 2 CMKs (data-tier: RDS/ElastiCache/Secrets Manager/S3/ECR;
  logs: CloudWatch Logs).
- **ECR**: 1 repository for the application image, image scanning on push.
- **AWS Common Components**: CloudWatch Log Groups + Alarms (CPU, 5xx
  rate, RDS CPU/storage, Fargate task count) + Dashboard; CloudTrail
  (management + S3/Secrets-Manager data events); GuardDuty; ACM
  certificate for the ALB (Route 53 DNS-validated); Route 53 hosted zone;
  AWS Backup plan for RDS (daily, 7-day retention); IAM roles (ECS task
  execution role, ECS task role, migration-runner task role, GitHub
  Actions OIDC deploy role) + IAM OIDC provider; SSM Session Manager
  access to Fargate tasks via ECS Exec (no bastion, no inbound ports).
- **CI/CD migration runner**: an on-demand ECS Fargate task definition
  (0.25 vCPU/0.5GB) for `alembic upgrade head`, launched by
  `aws ecs run-task` from CI/CD, running **inside the App VPC's own App
  subnet** with a dedicated, tightly-scoped security group (no inbound;
  outbound only to the Data-tier SG on 5432 and the Endpoints-subnet SG
  on 443).

## What is explicitly excluded from this phase (and why)

| Excluded | Reason | Next-phase status |
|---|---|---|
| CloudFront | Named "EDGE" tier, explicit user decision to exclude this build | Named next-phase addition if approved |
| AWS WAF | Same as CloudFront — no Web ACL in front of the ALB | Named next-phase addition if approved |
| AWS Network Firewall | Doc's ADR-6 recommends it, but out of scope for this build per user decision; NAT Gateways here are plain, not co-located with any firewall endpoint | Named next-phase addition if approved |
| AWS Transit Gateway | Superseded by the migration-runner decision below | Not planned unless a second VPC/environment is actually built |
| Management/Shared-Services VPC | Same as TGW — the doc's ADR-5/R27-R33 and the drawio's separate Mgmt VPC are not built. The CI/CD migration runner instead runs inside the App VPC's own App subnet with its own dedicated SG (no inbound; outbound only to Data SG:5432 and Endpoints SG:443) — an explicit, deliberate deviation from ADR-5, decided by the user | Not planned unless a second environment is actually built |
| Amazon API Gateway | Already "not deployed" per the doc's ADR-8 (SSE incompatible with its integration-timeout ceiling); consistent with this build | Named scaling path only if a partner API persona emerges |
| AWS Firewall Manager | Already "not deployed" per the doc's ADR-7 (single-account design, nothing to centrally propagate); consistent with this build | Revisit only if a second AWS account is created |
| Amazon Cognito / ALB OIDC listener | Per the doc's resolved Gap Q2, this build uses app-level JWT; only the Secrets Manager entry for the JWT signing key is provisioned, no Cognito infra | Not planned under the current auth model |
| SNS/SQS message brokers | No fan-out requirement (ADR-3/A6) | Not planned |
| EventBridge | No event-driven choreography requirement | Not planned |
| RDS read replica (bom.md's "NEW" R15b) | Not in the markdown doc's R1-R35 resource inventory; bom.md's own Gap Q14 recommends dropping it absent a confirmed read-heavy/reporting workload — this build follows that recommendation | Named scaling-path option per ADR-2 if a reporting workload is confirmed |

If/when CloudFront, WAF, Network Firewall, TGW, or the Mgmt VPC are
approved for a later phase, they should be added as new modules alongside
these (e.g. `modules/edge/cloudfront`, `modules/edge/waf`,
`modules/security/network-firewall`, `modules/network/transit-gateway`,
a second `modules/network/vpc` instantiation for the Mgmt VPC) — not by
reworking this phase's modules, so this phase's blast radius stays
contained.

## Directory layout

```
infra/terraform/
├── README.md                       (this file)
├── versions.tf                     (provider/backend requirements — backend intentionally unconfigured, see below)
├── variables.tf                    (root input variables)
├── main.tf                         (root module wiring)
├── outputs.tf                      (root outputs)
├── terraform.tfvars.example
└── modules/
    ├── network/
    │   ├── vpc/                    (App VPC: subnets, route tables, NAT, IGW, SGs, S3 GW + interface endpoints)
    │   └── dns-acm/                (Route 53 hosted zone, ACM cert, DNS validation)
    ├── security/
    │   ├── kms/                    (2 CMKs: data-tier, logs)
    │   └── secrets-iam/            (Secrets Manager entries for API keys/JWT key, IAM roles, GitHub OIDC)
    ├── compute/
    │   └── ecs/                    (ECS cluster, ALB, task def/service, autoscaling, app log group)
    ├── data/
    │   ├── rds/                    (RDS PostgreSQL Multi-AZ, native-managed master password)
    │   └── elasticache/            (ElastiCache Redis replication group, AUTH token secret)
    ├── observability/              (CloudWatch alarms/dashboard, CloudTrail, GuardDuty, AWS Backup)
    └── cicd/
        ├── ecr/                    (ECR repository)
        └── migration-runner/       (on-demand Fargate task def + dedicated SG, inside the App VPC)
```

## Before you apply

This repository ships **code only** — no `terraform apply` has been run,
and no AWS credentials exist in the environment that generated it.

1. **Configure a remote backend with locking** (S3 + DynamoDB, or
   Terraform Cloud) in `versions.tf` before the first real apply — local
   state is not acceptable for anything beyond a throwaway test. A
   commented example is in `versions.tf`.
2. Copy `terraform.tfvars.example` to `terraform.tfvars`, fill in every
   required value. Prefer environment variables (`TF_VAR_openrouter_api_key`
   etc.) or your CI/CD's secret store over a tfvars file on disk for the
   secret-valued inputs.
3. `terraform init`, then **always run and read `terraform plan`** before
   `apply` — review the destroy/replace list, not just the add/modify
   list, every time, per this project's IaC discipline.
4. The GitHub Actions workflow that deploys this app needs to be wired to
   assume `github_deploy_role_arn` (output) via OIDC — that workflow file
   itself is **not** part of this deliverable (CI/CD pipeline YAML is a
   natural follow-up, out of this task's scope — flagged, not built).

## Judgment calls made (not explicitly specified in the brief)

- **Two KMS CMKs, not one.** The brief said "1-2 CMKs" (R18). Split into
  a data-tier key (RDS/ElastiCache/Secrets Manager/S3/ECR) and a
  CloudWatch-Logs key, because CWL's key policy needs a
  `logs.<region>.amazonaws.com` service-principal grant with an
  encryption-context condition that doesn't belong on the data-tier
  key's policy. A single shared CMK would also satisfy R18 if preferred.
- **RDS credential rotation via RDS's native `manage_master_user_password`**
  feature, rather than hand-building a Secrets Manager secret + a
  bespoke/SAR-sourced rotation Lambda. This satisfies R17's "rotation
  enabled" requirement using an AWS-native mechanism and avoids this
  build having to pin an unverified Lambda SAR application ARN.
- **A 5th Secrets Manager secret for the ElastiCache Redis AUTH token.**
  R17 names 4 secrets (RDS, OpenRouter, Massive, JWT) but the doc's own
  traffic-matrix row F5 requires "Redis AUTH token from Secrets Manager."
  Added the 5th secret to satisfy F5 literally rather than silently
  dropping Redis AUTH.
- **ALB health check path** assumed `/api/health` — not specified in the
  brief; the app's actual health-check route is an application-owned
  detail (name the need, don't build the endpoint — see role boundary).
  Confirm/adjust this path once the backend's real health route is known.
- **ALB-request-count autoscaling target value** (1000 req/min/target) is
  a reasonable starting default, not a doc-specified figure — the brief
  says "autoscaling 2-20 on CPU>60%/ALB request count" without a numeric
  request-count target. Re-tune after real load data.
- **CloudTrail/Backup/GuardDuty/alarm SNS topic** live in a single
  `observability` module (reasonable module boundary — these are
  lifecycle-managed together as "the account's baseline detection/audit
  posture") rather than one module per service.
- **`ecs_cluster_name` passed into `secrets-iam` as a precomputed string**
  (`"${name_prefix}-cluster"`), not as a module output, specifically to
  break what would otherwise be a circular module dependency (the GitHub
  deploy role's IAM policy needs to scope `ecs:RunTask`/`ecs:UpdateService`
  to a specific cluster ARN, but the ECS module itself needs IAM role
  ARNs produced by `secrets-iam`). The literal string is kept in sync
  with the real cluster name because `compute/ecs` constructs the same
  cluster name internally from the same `name_prefix`.
- **CloudWatch Log Groups for the app and migration-runner tasks live
  inside their own compute/cicd modules** (not the `observability`
  module) to avoid a different circular dependency (ECS needs a log
  group to exist before task-definition registration; `observability`
  needed ECS's cluster/service names for alarms). `observability` only
  owns the ALB-access-log group and CloudTrail's own log group.
- **ALB access logs ship to a dedicated S3 bucket** (`modules/compute/ecs/alb_access_logs.tf`), not CloudWatch Logs. An earlier draft of this module set mistakenly provisioned a CloudWatch Log Group for ALB access logs under `observability`; ALB access-log delivery is an S3-only AWS mechanism, so that log group was dead (nothing could write to it). Fixed by moving the bucket into `compute/ecs` (co-located with the ALB it is lifecycle-bound to, avoiding a would-be circular dependency with `observability`, which itself depends on `compute/ecs`'s cluster/service/ALB outputs for alarms).
- **No AWS WAF Web ACL / CloudFront in front of the ALB's listener** is
  enforced by omission, not by a feature flag — there is no "turn on
  WAF later" toggle in this code; adding it later means adding a new
  module, per the exclusions table above.
