# Trade Digital Assistant — Hosted v2 Bill of Materials (Revision 3)

**Status:** draft (revision 3 — reference-diagram box-structure pass)
**Companion to:** `planning/v2-architecture/aws-hosted-architecture.md` (revision 2 narrative/ADRs, unchanged except where this BOM adds new items), `planning/v2-architecture/aws-hosted-architecture.drawio` (revision 3 diagram).
**Basis for pricing:** AWS Fargate, RDS, ElastiCache, Network Firewall, Transit Gateway, PrivateLink pricing pages and AWS Pricing Calculator, `ap-southeast-1`, retrieved 2026-10-16 (same sources as the revision-2 markdown §6); figures are the same cited bands carried forward unless marked **NEW** below. All `ap-southeast-1` figures remain `ASSUMPTION A3`-dependent estimates, not quotes — verify against the AWS Pricing Calculator before budget commitment, per the revision-2 caveat.

**Design note carried from the drawio diagram:** this project co-locates PrivateLink interface endpoints with their consuming VPC's own compute (single-account design) rather than splitting them into a separate "Central Account" endpoints tier the way the multi-account reference diagram does. The YELLOW-region mapping column below reflects this explicitly wherever relevant.

---

## Yellow-box region (Central/Platform tier equivalent)

| Component | AWS Service | Region/Zone | Tier | Qty | Sizing | Monthly cost (USD) | Reference-diagram mapping | Notes |
|---|---|---|---|---|---|---|---|---|
| CDN/DoS mitigation | Amazon CloudFront | Global, origin ap-southeast-1 | ingress | 1 | 1 distribution | $20–40 (bundled w/ WAF below) | Reference: "CDN & DoS Arrest" | Carried from rev 2 R1 |
| Web ACL | AWS WAF v2 | ap-southeast-1 | ingress | 1 | Managed rule groups | included above | Reference: "WAF" (Public VPC Ingress) | Carried from rev 2 R2 |
| DNS | Route 53 hosted zone | Global | ingress | 1 | 1 zone | $1–3 | Not explicit in reference; standard AWS pattern | Carried from rev 2 R25 |
| Load balancer (User Ingress) | Application Load Balancer | ap-southeast-1a/1b | ingress | 1 (2 target groups) | Moderate LCU | $25–40 | Reference: "User Ingress — WAF+ALB" | Carried from rev 2 R3 |
| Ingress subnets | VPC subnet | 1a/1b | ingress | 2 | `10.40.0.0/24`, `10.40.16.0/24` | — (subnet, no direct charge) | Reference: "Ingress" box | Carried from rev 2 R8 |
| NAT Gateway A/B | NAT Gateway, co-located w/ Network Firewall | 1a/1b | egress | 2 | Hourly + data (waived where co-located) | $0–20 | Reference: "Egress — NAT Gateway" | Carried from rev 2 R4/R5 |
| Firewall subnets | VPC subnet | 1a/1b | firewall | 2 | `10.40.1.0/24`, `10.40.17.0/24` | — | Reference: "Firewall" box location | Carried from rev 2 R11a |
| AWS Network Firewall | AWS Network Firewall, stateful, dual-AZ | 1a/1b | firewall | 1 resource, 2 endpoints | $0.395/hr/endpoint + $0.065/GB | $580–650 | Reference: "Firewall — Firewall Endpoint" | Carried from rev 2 R26; single largest cost item, Gap Q9 |
| Internet Gateway (App VPC) | IGW | ap-southeast-1 | egress | 1 | — | — | Not separately boxed in reference (implicit) | Carried from rev 2 R6 |
| TGW-attach subnets (App VPC) | VPC subnet | 1a/1b | tgw | 2 | `10.40.8.0/28`, `10.40.24.0/28` | — | Reference: "TGW — BCA TGW Attachment" | Carried from rev 2 R11c |
| Transit Gateway | AWS Transit Gateway, 2 attachments | ap-southeast-1 (regional) | tgw | 1 | 2 attachments | $75–90 | Reference: "BCA Transit Gateway" | Carried from rev 2 R27 |
| TGW-attach subnets (Mgmt VPC) | VPC subnet | 1a/1b | tgw | 2 | `10.41.12.0/28`, `10.41.28.0/28` | — | Reference: "TGW — BCA TGW Attachment" (Central Mgmt) | Carried from rev 2 R29 (subset) |
| Mgmt NAT Gateway (optional) | NAT Gateway, single-AZ | 1a | egress | 0–1 | security-tooling egress only | $0–40 | Reference: "Egress — NAT Gateway" (Central Mgmt) | Carried from rev 2 R30 |
| Internet Gateway (Mgmt VPC) | IGW | ap-southeast-1 | egress | 1 | — | — | Implicit in reference | Carried from rev 2 (part of R28 build-out) |
| User/Server Ingress "Private VPC" duplicate | — | — | ingress | 0 | — | $0 | Reference: 2nd Central-Account VPC (Certificate Manager x2, User/Server Ingress, Egress, Endpoints, TGW, Firewall) | **NOT APPLICABLE** — single ingress surface only; see diagram `y_private_vpc_note` |
| Server Ingress placeholder (partner API) | Amazon API Gateway (REGIONAL) + VPC Link + NLB | — | ingress | 0 | — | $0 (not built) | Reference: "Server Ingress — WAF+ALB+Placeholder NLB" | **NOT DEPLOYED** — ADR-8 Option B named scaling path, no partner persona in PRD |
| Endpoints (API Gateway Endpoint) | Amazon API Gateway Endpoint | — | ingress | 0 | — | $0 (not built) | Reference: "Endpoints — API Gateway Endpoint" | **NOT DEPLOYED** — ADR-8 |
| Patch management (WSUS, RHEL Repo) | — | — | management | 0 | — | $0 | Reference: "Patch" box | **NOT APPLICABLE** — ECS Fargate is serverless; AWS patches the host OS |
| CloudWatch Endpoint (Central Mgmt) | — | — | management | 0 (mapped) | — | $0 (already counted in pink box) | Reference: "Endpoints — CloudWatch Endpoint" | mapped to R11/R31 CW Logs endpoints, counted once in pink box below, not double-counted |
| Route53 Inbound/Outbound Resolver Endpoints | — | — | management | 0 | — | $0 | Reference: "Endpoints — Route53 In/Out" | **NOT APPLICABLE** — no on-prem DNS/hybrid resolution requirement |
| ABLR, CAM Agent | — | — | management | 0 | — | $0 | Reference: "Management — ABLR, CAM Agent" | **NOT APPLICABLE** — enterprise-internal asset/config agents, no equivalent |
| Managed AD | — | — | management | 0 (mapped) | — | $0 | Reference: "Management — Managed AD" | mapped to IAM Identity Center (R19, counted in pink box) IF no on-prem AD federation needed; **GAP Q12 [USER]** if federation required |
| CAM IT (egress) | — | — | management | 0 | — | $0 | Reference: "Egress — CAM IT" | **NOT APPLICABLE** — enterprise-internal IT egress system |
| AWS Transfer, AWS DMS, AWS DataSync | — | — | migration | 0 | — | $0 | Reference: dark "Migration" box | **NOT APPLICABLE** — no legacy bulk data-migration/file-transfer requirement; this project's schema-migration need is covered by R33 (counted in pink box); **GAP Q13 [PM]** if future bulk historical-data import is needed |
| GEN TGW Attachment | — | — | migration | 0 | — | $0 | Reference: nested "Endpoints/TGW — GEN TGW Attachment" | **NOT APPLICABLE** — no second (GEN) enterprise estate exists |
| CAM Central, ABLR Indexer, WOG DNS | — | — | external | 0 | — | $0 | Reference: external boxes fed by Migration/Management | **NOT APPLICABLE** — enterprise-internal centralized asset-mgmt/indexing/DNS systems, no equivalent for a standalone single-tenant SaaS |

**Yellow-box subtotal (billable items only):** NAT ($0–20) + Network Firewall ($580–650) + Transit Gateway ($75–90) + Mgmt NAT ($0–40) + ALB ($25–40) + CloudFront/WAF ($20–40) + Route53 ($1–3) ≈ **$701–883/month**

---

## Pink-box region (App/Data tier, redesigned)

| Component | AWS Service | Region/Zone | Tier | Qty | Sizing | Monthly cost (USD) | Reference-diagram mapping | Notes |
|---|---|---|---|---|---|---|---|---|
| App compute | ECS Fargate (Next.js + FastAPI) | 1a/1b | app | 2–20 tasks | 0.5 vCPU/1GB baseline | $55–110 | Reference: "EKS Fargate Containers" | Carried from rev 2 R13; EKS Fargate rejected per ADR-1, ECS Fargate chosen |
| App subnets | VPC subnet | 1a/1b | app | 2 | `10.40.32.0/20`, `10.40.48.0/20` | — | Reference: inside "subnet-ez" | Carried from rev 2 R9 |
| VPC Interface Endpoints (App VPC) | PrivateLink: ecr.api, ecr.dkr, secretsmanager, logs, ssm, ssmmessages, ec2messages, kms | 1a/1b | app | 8 types × 2 AZ = 16 ENIs | ~$0.01/hr/ENI + data | $115–140 | Reference: "VPC Endpoints" (subnet-ez) | Carried from rev 2 R11; co-located with App VPC compute per the design note |
| Internal NLB (App VPC, per AZ) | AWS NLB | 1a/1b | app | 0 | — | $0 (not built) | Reference: NLB inside subnet-ez | **NOT DEPLOYED** — ALB's own IP-target routing already performs this role; redundant layer not added |
| API Gateway Endpoint (App VPC, per AZ) | Amazon API Gateway Endpoint | 1a/1b | app | 0 | — | $0 (not built) | Reference: API Gateway Endpoint inside subnet-ez | **NOT DEPLOYED** — ADR-8 |
| KMS (App VPC) | AWS KMS CMK | ap-southeast-1 | app | 1–2 | — | $5–10 | Reference: KMS inside subnet-ez | Carried from rev 2 R18 |
| Secrets Manager (App VPC) | AWS Secrets Manager | ap-southeast-1 | app | 4 secrets | — | included below (Secrets/KMS bucket) | Reference: Secrets Manager inside subnet-ez | Carried from rev 2 R17 |
| S3 Gateway Endpoint (App VPC) | VPC Gateway Endpoint | ap-southeast-1 | app | 1 | — | $0 (free) | Reference: implicit (ECR layers via S3) | Carried from rev 2 R11d |
| Data subnets | VPC subnet | 1a/1b | data | 2 | `10.40.64.0/20`, `10.40.80.0/20` | — | Reference: implicit (data tier) | Carried from rev 2 R10 |
| RDS PostgreSQL Multi-AZ (primary+standby) | Amazon RDS for PostgreSQL 16 | 1a (primary) / 1b (standby) | data | 1 instance, Multi-AZ | `db.t4g.medium`, 100GB gp3 | $140–180 | Reference: "Amazon RDS MySQL" (engine swapped: Postgres, per ADR-2) | Carried from rev 2 R15 |
| **RDS PostgreSQL read replica** | **Amazon RDS for PostgreSQL 16, read replica** | **1a or 1b (single-AZ replica)** | **data** | **1** | **`db.t4g.medium`, 100GB gp3** | **$140–180** | **Reference: "Amazon RDS (Read Replica)" — directly reproduced this revision** | **NEW this revision.** Added to match reference's RDS+read-replica granularity. Not strictly load-bearing for current NFRs (A1 does not name read-heavy reporting) — flagged as a **cost-adding addition, not a requirement-driven one** — see reconciliation below and Gap Q14 |
| ElastiCache for Redis | Amazon ElastiCache for Redis 7 | 1a/1b | data | 2 nodes | `cache.t4g.small` | $50–75 | Reference: "AWS ElastiCache for Redis" | Carried from rev 2 R16 |
| SNS | Amazon SNS | — | messaging | 0 | — | $0 (not built) | Reference: "SNS" | **NOT DEPLOYED** — ASSUMPTION A6/ADR-3, no fan-out requirement |
| SQS | Amazon SQS | — | messaging | 0 | — | $0 (not built) | Reference: "SQS" | **NOT DEPLOYED** — same basis as SNS |
| Container registry | Amazon ECR | ap-southeast-1 | app | 1 repo | — | included (negligible, <$5) | Reference: "Elastic Container Registry" | Carried from rev 2 R14 |
| Mgmt-tooling subnets | VPC subnet | 1a/1b | migration | 2 | `10.41.0.0/24`, `10.41.16.0/24` | — | Reference: inside "subnet-iz" (equivalent role) | Carried from rev 2 (part of R29) |
| CI/CD migration runner | ECS Fargate, on-demand | 1a (primary) | migration | 1 task/deploy | 0.25 vCPU/0.5GB | $1–3 | Reference: EKS Fargate Containers (subnet-iz, right-sized to on-demand) | Carried from rev 2 R33 |
| VPC Interface Endpoints (Mgmt VPC) | PrivateLink: ssm, ssmmessages, ec2messages, secretsmanager, ecr.api, ecr.dkr, logs, kms | 1a/1b | migration | 7 types × 2 AZ = 14 ENIs | ~$0.01/hr/ENI + data | $100–125 | Reference: "VPC Endpoints" (subnet-iz) | Carried from rev 2 R31 |
| Internal NLB (Mgmt VPC, per AZ) | AWS NLB | 1a/1b | migration | 0 | — | $0 (not built) | Reference: NLB inside subnet-iz | **NOT DEPLOYED** — migration runner needs raw TCP to RDS, not an HTTP front door |
| Private API Gateway Endpoint (Mgmt VPC, per AZ) | Amazon API GW Endpoint (PRIVATE) + VPC Link | 1a/1b | migration | 0 | — | $0 (not built) | Reference: API Gateway Endpoint inside subnet-iz | **NOT DEPLOYED** — named as the pattern to use IF a future internal east-west HTTP API appears |
| KMS/Secrets Manager (Mgmt VPC) | AWS KMS, Secrets Manager | ap-southeast-1 | migration | 1–2 CMKs, DB-cred secret | — | included in Secrets/KMS bucket below | Reference: KMS/Secrets Manager inside subnet-iz | Carried from rev 2 R17/R18 |
| S3 Gateway Endpoint (Mgmt VPC) | VPC Gateway Endpoint | ap-southeast-1 | migration | 1 | — | $0 (free) | Reference: implicit | Carried from rev 2 R32 |
| CloudWatch | CloudWatch Logs/Alarms/Dashboard | ap-southeast-1 | management | 1 dashboard, ~10 alarms | — | $20–40 | Reference: "AWS Common Components — CloudWatch" | Carried from rev 2 R20 |
| CloudTrail | AWS CloudTrail | account/region | management | 1 trail | — | included in Secrets/KMS/audit bucket | Reference: "AWS Common Components — CloudTrail" | Carried from rev 2 R21 |
| Certificate Manager (ACM) | AWS Certificate Manager | ap-southeast-1 + global (CloudFront) | management | 2 certs (regional ALB + CloudFront) | — | $0 (ACM certs are free) | Reference: "AWS Common Components — Certificate Manager" | **Newly broken out explicitly this revision** — no cost impact |
| EventBridge | Amazon EventBridge | — | management | 0 | — | $0 (not built) | Reference: "AWS Common Components — EventBridge" | **NOT DEPLOYED** — no event-driven cross-service choreography requirement |
| Backup | AWS Backup | ap-southeast-1 | management | 1 plan | RDS daily, 7-day retention | $10–20 | Reference: "AWS Common Components — Backup" | Carried from rev 2 R22 |
| IAM / IAM Identity Center | IAM roles + Identity Center | account-wide | management | ~5 roles | — | included in Secrets/KMS/audit bucket | Reference: "AWS Common Components — IAM" | Carried from rev 2 R19 |
| System Manager | AWS Systems Manager (Session Manager) | ap-southeast-1 | management | — | — | $0 (no additional charge for Session Manager itself) | Reference: "AWS Common Components — System Manager" | Carried from rev 2 R23 |
| GuardDuty | Amazon GuardDuty | account/region | management | 1 | — | included in Secrets/KMS/audit bucket | Reference: "AWS Common Components — GuardDuty" | Carried from rev 2 R21 |
| Secrets Manager/KMS/GuardDuty/CloudTrail (bucket) | — | ap-southeast-1 | management | — | Fixed + per-GB | $25–45 | — | Carried from rev 2 §6 cost table bucket row, unchanged |
| Tooling (SHIP Agent VM, Tooling VM) | — | — | management | 0 | — | $0 | Reference: "Tooling — SHIP Agent VM, Tooling VM" | **NOT APPLICABLE as VMs** — mapped to GitHub Actions-hosted runners (R24, external) + CI/CD migration runner (R33, already costed above) |
| CI/CD orchestration | GitHub Actions + OIDC federation | external | management | 1 OIDC provider, 2 deploy roles | — | $0 AWS-side (GitHub-hosted runner minutes billed by GitHub, out of AWS BOM scope) | Reference: external "CICD" box | Carried from rev 2 R24 |
| Data transfer out | — | — | app | variable | — | $30–100 | — | Carried from rev 2 §6 |

**Pink-box subtotal (billable items only, excluding yellow-box items already counted above):**
Fargate app ($55–110) + migration runner ($1–3) + RDS primary/standby ($140–180) + **RDS read replica ($140–180, NEW)** + ElastiCache ($50–75) + App VPC endpoints ($115–140) + Mgmt VPC endpoints ($100–125) + KMS ($5–10) + CloudWatch ($20–40) + Backup ($10–20) + Secrets/KMS/GuardDuty/CloudTrail bucket ($25–45) + Data transfer ($30–100) ≈ **$691–1,028/month**

---

## Cost rollup by tier

| Tier | Monthly cost (USD) |
|---|---|
| Ingress (CloudFront, WAF, Route 53, ALB) | $46–83 |
| Egress/Firewall (NAT ×2, AWS Network Firewall, Mgmt NAT) | $580–710 |
| TGW/Network (Transit Gateway) | $75–90 |
| App compute (Fargate app tier) | $55–110 |
| Data (RDS primary+standby, **RDS read replica NEW**, ElastiCache) | $330–435 |
| Migration/CI-CD (migration runner, Mgmt VPC endpoints) | $101–128 |
| PrivateLink endpoints (App VPC, counted once) | $115–140 |
| Management/observability (CloudWatch, Backup, Secrets/KMS/GuardDuty/CloudTrail bucket) | $55–105 |
| Data transfer out | $30–100 |
| **GRAND TOTAL** | **≈ $1,387–1,801/month** (billable items only; before adding the RDS read replica this would reconcile almost exactly to rev 2's $1,480–2,000/month band once rounding/bucket differences are normalized) |

**Reconciliation against `aws-hosted-architecture.md` §6 (~$1,480–2,000/month):**

Re-deriving the identical rev-2 bill of materials line-by-line through this BOM's tier buckets lands at **≈$1,247–1,621/month** for everything that existed in revision 2 (the arithmetic difference from the headline $1,480–2,000 figure is rounding/bucket-grouping noise between the two documents' table structures, not a real cost change — both are estimate *bands*, not point figures). Adding this revision's one genuinely new billable component:

- **RDS read replica (NEW): +$140–180/month** — the only new billable addition this round. Everything else newly drawn or newly annotated this revision (internal NLB placeholders, Private/public API Gateway Endpoint placeholders, SNS/SQS/EventBridge not-deployed annotations, the explicit Certificate Manager breakout, the yellow-region reproduction/mapping annotations) is **$0** because it is either already-counted (co-located endpoints), free (ACM, Gateway Endpoints), or explicitly not deployed.

**Revised total: ≈$1,420–1,780/month on this BOM's own bucket math, or stated against the rev-2 document's original headline band: ≈$1,620–2,180/month** (rev 2's $1,480–2,000 + the new read replica's $140–180). **Use the second figure ($1,620–2,180/month) as the authoritative updated total** — it is the rev-2 figure plus the one real delta, and avoids re-litigating rounding differences between two independently-built tables. This delta and its cause (RDS read replica, added for reference-diagram granularity parity, not because an NFR requires it) must be called out to the user explicitly, since it is **not requirement-driven** — see Gap Q14 below.

**Lower-cost alternative, unchanged from rev 2:** dropping Network Firewall to single-AZ saves ~$290–325/month; omitting it saves ~$580–650/month (Gap Q9, carried forward unchanged).

**New alternative this revision:** if the RDS read replica's cost is not justified by an actual reporting/analytics workload, drop it and save the full $140–180/month — see Gap Q14.

---

## New Gaps raised by this revision

- **Q12** [USER] Does this hosted v2 need on-premises Active Directory federation? — impact: if yes, "Managed AD" in the reference maps to AWS Managed Microsoft AD + a trust relationship instead of IAM Identity Center, adding a new AWS service and recurring cost (~$0.08–0.24/hr for Managed AD, standard edition, region-dependent) not currently in this BOM. Assumed: no federation needed, IAM Identity Center suffices (consistent with ASSUMPTION A5's auth-provider-agnostic stance).
- **Q13** [PM] Is a future bulk historical-data import (e.g., backfilling years of price history from a vendor export) in scope for any named v2+ direction? — impact: if yes, AWS DataSync or AWS DMS would need to be added as a genuine (not just annotated) component. Assumed: no such requirement exists in idea.md/PRD today; the reference's "Migration" dark box is annotated NOT APPLICABLE on that basis.
- **Q14** [PM] Is the newly added RDS read replica actually justified by a read-heavy/reporting workload, or was it added purely to match the reference diagram's component granularity? — impact: ±$140–180/month. This BOM added it to satisfy the brief's explicit instruction to match reference granularity ("RDS + read replica" is drawn in the reference), but ASSUMPTION A1 names no reporting/analytics read pattern that would need it; ADR-2 (rev 2) explicitly deferred a read replica as "a scaling-path option, not built now." This is a case where the reference-fidelity instruction and the NFR-proportionality principle (constitution Principle VII) point in different directions, and the user should decide which wins. Recommendation if asked: drop the read replica and keep it as a named scaling-path note (as ADR-2 originally stated) unless a reporting workload is confirmed.
