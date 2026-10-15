# Trade Digital Assistant — Hosted Multi-Tenant AWS Architecture (v2 Planning Artifact)

**Status:** draft (revision 2 — detail pass)
**Sources:** `agent-docs/idea.md` (v1 product spec); `planning/product-req-document(PRD).md` §§1-8 (PRD §9 names hosted multi-user deployment as an explicit v2 direction, out of v1 scope); `planning/constitution.md` v1.0.0; `agent-docs/solution-architect/Sample-AWS-ArchitectureDiagram.jpg` (diagramming style and granularity reference); user-approved task brief; AWS pricing pages (Network Firewall, Transit Gateway, PrivateLink) retrieved 2026-10-16; AWS API Gateway quotas documentation retrieved 2026-10-16.
**Target platform:** AWS, single account, single region.
**Revision note:** this revision adds, at the user's explicit request, the network/resource granularity the first draft lacked: per-tier VPC endpoints, a Transit-Gateway-connected second (Management/Shared-Services) VPC, AWS Network Firewall, an explicit Firewall Manager decision, and an explicit API Gateway decision. Nothing from the first draft (NFR baseline, resilience/DR, security control table, trade-off matrices) has been removed — this is additive. Every new element is sized and justified for this application specifically, not copied 1:1 from the enterprise reference diagram's multi-account/EKS/TGW-mesh scale.

**Scope note (read first):** This document is an explicitly v2-scoped planning artifact. It does **not** describe, replace, or modify the v1 product, which remains a single-user, no-auth, single-Docker-container, SQLite-backed application with no hosted deployment. v1's constitution Principle V ("Single-User Simplicity by Design") and Principle I ("Fixed v1 Scope") are **not violated** by this document's existence — the user explicitly approved this as a separate, clearly-labeled v2 initiative when the Principle I/V conflict was raised previously. Nothing here is to be built under the v1 label, and no part of the v1 codebase, Dockerfile, or deployment scripts changes as a result of this document. This document also does not design application-level authentication/authorization logic — it designs the infrastructure placements (ALB, Cognito or app-auth, Secrets Manager) that an application-level auth implementation would use; the auth provider and session model remain a Gap for product/user decision.

---

## 0. Summary

Recommended: a single-account, single-region (`ap-southeast-1`) **two-VPC** AWS deployment — an **App/Data VPC** running the Next.js/FastAPI app on **ECS Fargate** behind an **ALB + CloudFront + WAF + AWS Network Firewall** ingress/egress tier, backed by **Amazon RDS for PostgreSQL (Multi-AZ)** and **ElastiCache Redis**, plus a separate **Management/Shared-Services VPC** hosting CI/CD-triggered tooling (a database-migration runner, optional security tooling) — connected to the App/Data VPC by a single **AWS Transit Gateway** with least-privilege, CIDR-scoped route tables. Both VPCs use per-AZ **VPC Interface Endpoints** (ECR, Secrets Manager, CloudWatch Logs, SSM/SSM Messages/EC2 Messages, KMS) and an **S3 Gateway Endpoint**, so control-plane and image-pull traffic never crosses the public internet. **AWS Firewall Manager is explicitly not deployed** (single-account design — see ADR-7) and **API Gateway is explicitly not added** as the application's ingress (SSE's long-lived streaming is incompatible with API Gateway's capped integration timeout — see ADR-8); the ALB remains the sole ingress for both REST and SSE.

Target scale remains **low hundreds to low thousands of concurrent users** (`ASSUMPTION A1`), proportionate to a solo/small-team operational model (constitution Principle VII). Adding the per-tier endpoints, Network Firewall, and Transit Gateway/second VPC raises the estimated steady-state cost from the first draft's **~$640–950/month** to **~$1,480–2,000/month** (§6) — AWS Network Firewall's two stateful inspection endpoints (~$0.395/hr each, `AWS Network Firewall pricing, retrieved 2026-10-16`) are now the single largest line item, roughly as expensive as the entire previous design combined. This cost jump is flagged explicitly, not buried: §6 gives a lower-cost alternative (single-AZ firewall, or omit Network Firewall and rely on security groups only) as an explicit trade-off row, and Gap Q9 puts the budget decision to the user.

---

## 1. Requirements and NFR baseline

### Assumptions

| ID | Assumption | Why it matters | Basis |
|---|---|---|---|
| A1 | Target scale is 200–2,000 concurrent authenticated users, each holding one open SSE connection, generating low/moderate API request volume (watchlist/trade/chat actions, not high-frequency trading). | Drives Fargate task count, ALB/NLB sizing, RDS instance class, and whether ElastiCache is justified. | `ASSUMPTION A1` — brief states "low hundreds to low thousands of concurrent users, not millions"; no PRD figure exists because v1 PRD explicitly has no hosted-multi-user NFRs. |
| A2 | This is a production-grade hosted SaaS (not a staging/demo environment) — Multi-AZ HA is required for the data tier and the app tier spans ≥2 AZs. | Determines whether to pay for Multi-AZ RDS, 2+ Fargate tasks across AZs, 2 NAT Gateways, and dual-AZ Network Firewall vs single-AZ. | `ASSUMPTION A2` — brief frames this as "genuine multi-tenant, hosted" service; treated as production-intent, not a disposable demo. |
| A3 | Region: `ap-southeast-1` (Singapore). No data-residency or compliance regime has been named. | Determines AZ count/names, service availability, and egress latency to OpenRouter/Massive endpoints (both US-hosted). | `ASSUMPTION A3` — brief explicitly invites a region choice ("ap-southeast-1 or us-east-1 — ask no one, just state the assumption"). `us-east-1` is the lower-latency alternative to OpenRouter/Massive and is listed as the scaling path in §6. |
| A4 | Single AWS account, single region, no DR to a second region for v2. Cross-AZ HA only. | Keeps the design proportionate (constitution Principle VII); multi-region is named as a scaling path, not built now. | `ASSUMPTION A4` — brief instructs "right-size... single AWS account, single-region." Note: this revision adds a **second VPC**, not a second account or region — see A8 below for why. |
| A5 | Auth/session model is deferred to a future app-level design; this document places infra (ALB, Cognito or app-auth tier, Secrets Manager for JWT signing keys) but does not pick the provider. | Avoids designing application auth logic, which the brief explicitly excludes. | `ASSUMPTION A5` — brief: "DO NOT design the application-level auth logic itself." |
| A6 | SSE fan-out does not require a message broker (SNS/SQS/Kafka) — each Fargate task independently polls/holds its own in-memory price cache per the v1 architecture pattern, refreshed from a shared source (ElastiCache or a lightweight polling task), and pushes to its own connected clients. No price-tick fan-out via SQS/SNS is introduced. | Keeps the app tier stateless-enough for Fargate autoscaling without over-engineering a pub/sub layer for a moderate-scale, single-direction price stream. | `ASSUMPTION A6` — idea.md §6 "Shared Price Cache... supports future multi-user scenarios without changes to the data layer"; ElastiCache is the natural shared-cache upgrade path, not a message bus. |
| A7 | No numeric LLM response-latency SLO exists (carried over from v1 constitution `TODO(NFR-3-SLO)`); this design does not invent one. | Avoids fabricating a latency figure the constitution itself declines to set. | `planning/constitution.md` §Technical Constraints, `TODO(NFR-3-SLO)` |
| **A8** | **A second VPC (Management/Shared-Services) connected by Transit Gateway is warranted now**, not deferred, because (a) CI/CD-triggered database migrations need direct network access to RDS in the private-data subnet without exposing RDS to the internet or to the app tier's own security group, and (b) a named v2+ direction (a second environment, e.g. staging) can attach to the same Transit Gateway later without re-cabling the App/Data VPC. This is a narrower justification than the reference diagram's multi-account estate — one TGW, two VPCs, two attachments, not a hub for many spokes. | Determines whether TGW is built now (chosen) vs. deferred until a second VPC/account actually exists. | `ASSUMPTION A8` — user brief requires TGW either be justified-and-built or explicitly deferred-with-reason; this is the "legitimate reason" branch (CI/CD-to-data-tier access + future second-environment attachment), not a silent omission. See ADR-5. |
| **A9** | **AWS Network Firewall is scoped to egress (outbound) inspection only** — a stateful domain allow-list permitting HTTPS egress only to the OpenRouter and Massive/Polygon.io API domains — not to inbound/ingress traffic, which is already covered by CloudFront + WAF + ALB security groups. | Determines firewall subnet placement (behind the app/data tier's egress path, not in front of the ALB) and keeps the firewall's job (SSRF/exfiltration containment) distinct from WAF's job (web-exploit filtering). | `ASSUMPTION A9` — no PRD requirement names a specific compliance driver for firewall; this is the generically-defensible "least privilege egress" use case Network Firewall is built for. See ADR-6. |
| **A10** | **API Gateway is not added** as the application's ingress mechanism; the ALB remains the sole ingress for both REST (`/api/*`) and SSE (`/api/stream/prices`). | Avoids a technically incompatible component (API Gateway's capped integration timeout vs. a multi-hour SSE connection) and avoids speculative infrastructure for a partner/API-client persona that doesn't exist in the PRD. | `ASSUMPTION A10` — AWS API Gateway integration timeout is capped (documented maximum, not configurable upward) at a duration far shorter than an SSE session's lifetime; idea.md and the PRD name no third-party/API-client persona. See ADR-8. |

### NFRs

| Area | Target | Basis |
|---|---|---|
| Throughput (RPS, peak and average) | Average: ~2,000 concurrent SSE connections pushing at 500ms cadence (≈4,000 msgs/sec server-side fan-out across all tasks); REST API traffic (trade/watchlist/chat) estimated at low tens of RPS average, low hundreds RPS peak. | `ASSUMPTION A1` |
| Latency (p95/p99 per critical path) | SSE tick delivery: no harder than v1's existing ~500ms cadence (not tightened). REST API (trade execution, watchlist CRUD): p95 < 500ms excluding LLM calls. LLM chat round-trip: no SLO set (see A7). | `ASSUMPTION A1`, carried constitution `TODO(NFR-3-SLO)` |
| Availability (SLA/SLO) | 99.9% monthly (≈43 min/month downtime budget) for the hosted service, consistent with a 2-AZ ECS Fargate + Multi-AZ RDS design; not a 99.99%+ hyperscale target. | `ASSUMPTION A2` |
| Data durability and consistency | RDS PostgreSQL Multi-AZ synchronous replication; automated backups with 7-day point-in-time recovery (PITR); RPO ≈ 5 min (last successful WAL shipment), RTO ≈ 5-10 min (automatic Multi-AZ failover). Trade execution remains atomic (constitution Principle IV) — enforced at the Postgres transaction level, same logical guarantee as v1's SQLite transaction, now across a networked DB. | `ASSUMPTION A2`; constitution Principle IV |
| Compliance / residency | None named. No PCI/HIPAA/SOC2 regime specified — this is simulated-money trading (constitution Principle III carries over: the hosted version must still disclose "simulated"). | PRD §9 names multi-tenancy as v2 but sets no compliance target; `ASSUMPTION A1` |

---

## 2. High-level architecture

This is a **three-tier web application with an edge/CDN layer**, deployed as independently scalable containerized services on ECS Fargate, backed by a managed relational database and an optional cache, inside an App/Data VPC with public/firewall/app/data/endpoints subnet segmentation, plus a second, smaller Management/Shared-Services VPC reached only via Transit Gateway for CI/CD-to-data-tier access. The style fits the NFR baseline because: (a) traffic is moderate and bursty rather than massive-scale, so a managed-container platform (Fargate) avoids Kubernetes operational overhead disallowed by Principle VII; (b) the SSE push pattern is naturally stateless-per-connection (EventSource auto-reconnects), so horizontal autoscaling of app tasks behind an ALB works without sticky sessions or a message broker; (c) the existing schema is already `user_id`-keyed, so moving from SQLite to Postgres is a storage-engine swap, not a data-model rewrite; (d) the second VPC exists for one narrow reason (isolated CI/CD-to-database network path) rather than as a general-purpose "management account" — matching the reference diagram's segmentation *pattern* without matching its multi-account *scale*.

```mermaid
flowchart LR
    subgraph Users["Internet users (browsers)"]
        U[Trader browsers\nmultiple tenants]
    end

    subgraph External["External SaaS (internet egress only)"]
        OR[OpenRouter / Cerebras\nLLM inference]
        MK[Massive / Polygon.io\nmarket data API]
    end

    subgraph System["Trade Digital Assistant — Hosted v2"]
        APP[Trade Digital Assistant\nWeb App + API]
    end

    U -->|HTTPS 443\nlogin, trade, chat, SSE prices| APP
    APP -->|HTTPS 443 egress, firewall-filtered\nchat completions| OR
    APP -->|HTTPS 443 egress, firewall-filtered\nquote polling| MK
```

### 2.2 Container-level view (two VPCs, Transit Gateway)

```mermaid
flowchart TB
    subgraph Edge["Edge (public internet facing)"]
        CF[CloudFront + AWS WAF]
    end

    subgraph AppVPC["App/Data VPC — vpc-tda-app-prod — 10.40.0.0/16"]
        ALB[Application Load Balancer]
        subgraph FirewallTier["Firewall subnets"]
            NGFW[AWS Network Firewall\nstateful egress inspection]
            NAT[NAT Gateway]
        end
        subgraph AppTier["App tier (private-app subnets)"]
            FE[Next.js SSR/static container]
            BE[FastAPI container\nREST + SSE]
        end
        subgraph DataTier["Data tier (private-data subnets)"]
            PG[(RDS PostgreSQL\nMulti-AZ)]
            RD[(ElastiCache Redis)]
        end
        EP1[VPC Interface Endpoints\nECR, Secrets Manager, CW Logs, SSM, KMS]
        S3GW1[S3 Gateway Endpoint]
        TGWAttachA[TGW attachment]
    end

    subgraph TGW["AWS Transit Gateway (single, regional)"]
        TGWCore[TGW route tables\nCIDR-scoped, least privilege]
    end

    subgraph MgmtVPC["Management/Shared-Services VPC — vpc-tda-mgmt-prod — 10.41.0.0/16"]
        Runner[CI/CD migration runner\nECS Fargate, on-demand]
        EP2[VPC Interface Endpoints\nSSM, Secrets Manager, ECR, CW Logs, KMS]
        S3GW2[S3 Gateway Endpoint]
        MgmtNAT[NAT Gateway\noptional egress for security tooling]
        TGWAttachB[TGW attachment]
    end

    subgraph CICD["GitHub Actions (external, OIDC)"]
        GH[CI/CD pipeline]
    end

    CF -->|HTTPS 443| ALB
    ALB -->|HTTP 8000| FE
    ALB -->|HTTP 8000 /api/*| BE
    BE -->|TCP 5432, TLS| PG
    BE -->|TCP 6379, TLS| RD
    BE -->|HTTPS 443, firewall-filtered| NGFW
    NGFW --> NAT --> Edge2[Internet: OpenRouter, Massive]
    BE -.->|PrivateLink| EP1
    GH -->|ecs run-task via AWS API, IAM OIDC| Runner
    Runner ==>|TGW, TCP 5432 TLS\nscoped to data subnets only| TGWAttachA
    TGWAttachA === TGWCore === TGWAttachB
    Runner -.->|PrivateLink| EP2
```

### 2.3 Network and subnet topology

Single AWS account, single region `ap-southeast-1` (`ASSUMPTION A3`), **two VPCs**: App/Data VPC `10.40.0.0/16` and Management/Shared-Services VPC `10.41.0.0/16`, each spanning two Availability Zones (`ap-southeast-1a`, `ap-southeast-1b`) for the Multi-AZ HA target (`A2`), connected by a single Transit Gateway with CIDR-scoped route tables (`A8`). This supersedes the first draft's "no dedicated management subnet" decision for CI/CD-to-database traffic specifically (ADR-4 is retained for *human operator* SSM access, which still has no dedicated subnet — see below) while adding dedicated **firewall** and **endpoints** subnets per AZ in the App/Data VPC, mirroring the reference diagram's boxed "Ingress / Firewall / Endpoints / TGW" grouping per VPC.

```mermaid
flowchart TB
    subgraph Internet["Internet"]
        Browser["Trader browsers"]
        OpenRouterSvc["OpenRouter / Cerebras API"]
        MassiveSvc["Massive / Polygon.io API"]
        GHA["GitHub Actions (OIDC)"]
    end

    CFWAF["CloudFront + AWS WAF"]

    subgraph Region["AWS Region ap-southeast-1 — Account: trade-digital-assistant-prod (single account)"]

        subgraph TGW["AWS Transit Gateway — tgw-tda-prod"]
            TGWRT["TGW route tables:\nApp-VPC-RT -> 10.41.0.0/24,10.41.16.0/24 (mgmt-tooling only)\nMgmt-VPC-RT -> 10.40.64.0/20,10.40.80.0/20 (data subnets only)"]
        end

        subgraph AppVPC["App/Data VPC — vpc-tda-app-prod — 10.40.0.0/16"]

            subgraph AZa1["Availability Zone A (ap-southeast-1a)"]
                subgraph IngA["Ingress subnet A — 10.40.0.0/24 (tier: public-ingress)"]
                    ALBa["ALB ENI"]
                end
                subgraph FwA["Firewall subnet A — 10.40.1.0/24 (tier: firewall)"]
                    NGFWa["Network Firewall endpoint A"]
                    NATa["NAT Gateway A"]
                end
                subgraph EpA["Endpoints subnet A — 10.40.4.0/24 (tier: endpoints)"]
                    EPSa["Interface Endpoints:\necr.api, ecr.dkr, secretsmanager,\nlogs, ssm, ssmmessages,\nec2messages, kms"]
                end
                subgraph TgwA["TGW-attach subnet A — 10.40.8.0/28 (tier: tgw)"]
                    TGWENIa["TGW attachment ENI A"]
                end
                subgraph AppA["App subnet A — 10.40.32.0/20 (tier: private-app)"]
                    FargateA["ECS Fargate tasks\n(Next.js + FastAPI)"]
                end
                subgraph DataA["Data subnet A — 10.40.64.0/20 (tier: private-data)"]
                    RDSPrimary["RDS PostgreSQL\nprimary"]
                    RedisA["ElastiCache Redis\nnode A"]
                end
            end

            subgraph AZb1["Availability Zone B (ap-southeast-1b)"]
                subgraph IngB["Ingress subnet B — 10.40.16.0/24 (tier: public-ingress)"]
                    ALBb["ALB ENI"]
                end
                subgraph FwB["Firewall subnet B — 10.40.17.0/24 (tier: firewall)"]
                    NGFWb["Network Firewall endpoint B"]
                    NATb["NAT Gateway B"]
                end
                subgraph EpB["Endpoints subnet B — 10.40.20.0/24 (tier: endpoints)"]
                    EPSb["Interface Endpoints\n(mirrors EpA)"]
                end
                subgraph TgwB["TGW-attach subnet B — 10.40.24.0/28 (tier: tgw)"]
                    TGWENIb["TGW attachment ENI B"]
                end
                subgraph AppB["App subnet B — 10.40.48.0/20 (tier: private-app)"]
                    FargateB["ECS Fargate tasks\n(Next.js + FastAPI)"]
                end
                subgraph DataB["Data subnet B — 10.40.80.0/20 (tier: private-data)"]
                    RDSStandby["RDS PostgreSQL\nMulti-AZ standby"]
                    RedisB["ElastiCache Redis\nnode B (replica)"]
                end
            end

            IGW1["Internet Gateway"]
            S3GW1["S3 Gateway Endpoint\n(route-table entry, no ENI)"]
        end

        subgraph MgmtVPC["Management/Shared-Services VPC — vpc-tda-mgmt-prod — 10.41.0.0/16"]
            subgraph AZa2["ap-southeast-1a"]
                subgraph MgmtToolA["Mgmt-tooling subnet A — 10.41.0.0/24"]
                    RunnerA["CI/CD migration runner\n(ECS Fargate, on-demand)"]
                end
                subgraph MgmtEpA["Mgmt-endpoints subnet A — 10.41.4.0/24"]
                    MEPa["Interface Endpoints:\nssm, ssmmessages, ec2messages,\nsecretsmanager, ecr.api, ecr.dkr,\nlogs, kms"]
                end
                subgraph MgmtEgA["Mgmt-egress subnet A — 10.41.8.0/24"]
                    MNATa["NAT Gateway\n(optional, security tooling)"]
                end
                subgraph MgmtTgwA["TGW-attach subnet A — 10.41.12.0/28"]
                    MTGWa["TGW attachment ENI A"]
                end
            end
            subgraph AZb2["ap-southeast-1b"]
                subgraph MgmtToolB["Mgmt-tooling subnet B — 10.41.16.0/24"]
                    RunnerB["CI/CD migration runner\n(standby capacity)"]
                end
                subgraph MgmtEpB["Mgmt-endpoints subnet B — 10.41.20.0/24"]
                    MEPb["Interface Endpoints (mirrors MEPa)"]
                end
                subgraph MgmtEgB["Mgmt-egress subnet B — 10.41.24.0/24"]
                    MNATb["NAT Gateway B (optional)"]
                end
                subgraph MgmtTgwB["TGW-attach subnet B — 10.41.28.0/28"]
                    MTGWb["TGW attachment ENI B"]
                end
            end
            IGW2["Internet Gateway (mgmt VPC)"]
            S3GW2["S3 Gateway Endpoint"]
        end
    end

    Browser -->|F1 HTTPS 443| CFWAF
    CFWAF -->|F2 HTTPS 443| ALBa
    CFWAF -->|F2 HTTPS 443| ALBb
    ALBa -->|F3 HTTP 8000| FargateA
    ALBb -->|F3 HTTP 8000| FargateB
    IGW1 --- IngA
    IGW1 --- IngB
    ALBa --- IGW1
    ALBb --- IGW1

    FargateA -->|F4 TCP 5432 TLS| RDSPrimary
    FargateB -->|F4 TCP 5432 TLS| RDSPrimary
    RDSPrimary -.->|sync replication| RDSStandby
    FargateA -->|F5 TCP 6379 TLS| RedisA
    FargateB -->|F5 TCP 6379 TLS| RedisA
    RedisA -.->|replication| RedisB

    FargateA -->|F6a HTTPS 443, egress| NGFWa
    FargateB -->|F6a HTTPS 443, egress| NGFWb
    NGFWa -->|F6b allow-listed domains only| NATa
    NGFWb -->|F6b allow-listed domains only| NATb
    NATa --> IGW1
    NATb --> IGW1
    IGW1 -->|F6c| OpenRouterSvc
    IGW1 -->|F6c| MassiveSvc

    FargateA -.->|F7 PrivateLink| EPSa
    FargateB -.->|F7 PrivateLink| EPSb
    FargateA -.->|F8 S3 Gateway route| S3GW1
    FargateB -.->|F8 S3 Gateway route| S3GW1

    GHA ==>|F9 ecs run-task, IAM OIDC, AWS API over internet, no VPC path| RunnerA
    RunnerA -.->|F10 PrivateLink| MEPa
    RunnerA -.->|F8b S3 Gateway route| S3GW2
    RunnerA ==>|F11 TCP 5432 TLS, via TGW,\nscoped to data subnets only| MTGWa
    MTGWa === TGWRT === TGWENIa
    TGWENIa --- DataA
    MNATa --> IGW2
```

**Route tables (App/Data VPC):**
- Ingress subnets (A, B): default route `0.0.0.0/0 → IGW`. Host ALB ENIs only — no NAT, no firewall endpoint, no application compute here. Inbound-only tier; outbound WAF/CloudFront already filters at the edge.
- Firewall subnets (A, B): host the Network Firewall endpoint and the NAT Gateway side-by-side (AWS's recommended co-location pattern — see cost note below). Default route `0.0.0.0/0 → IGW` for the NAT Gateway's own outbound path; return traffic for app/data subnets is routed in via the Network Firewall endpoint, not directly.
- App subnets (A, B): default route `0.0.0.0/0 → Network Firewall endpoint` in the same AZ (not directly to NAT as in the first draft — all egress now passes stateful domain-allow-list inspection first). Route to the local Endpoints subnet's interface-endpoint ENIs for AWS API calls stays inside the VPC. Route `10.41.0.0/24` and `10.41.16.0/24` (mgmt-tooling subnets only) is **not** present here — the App subnet has no path to the Mgmt VPC at all; only the Data subnet does (least privilege).
- Data subnets (A, B): **no default route to the internet** — only the local VPC CIDR route, plus a scoped static route `10.41.0.0/24, 10.41.16.0/24 → TGW attachment` for the CI/CD migration runner's Postgres access (F11). RDS and ElastiCache remain unreachable from the internet and unreachable for general egress.
- Endpoints subnets (A, B): local VPC route only; each interface endpoint's ENI is addressable from App and Data subnets via the local route table, no NAT/IGW path needed or present.
- TGW-attach subnets (A, B): dedicated per AWS best practice (TGW attachments should not share a subnet with workloads); local VPC route plus the TGW association.

**Route tables (Management/Shared-Services VPC):**
- Mgmt-tooling subnets (A, B): default route `0.0.0.0/0 → Mgmt NAT Gateway` (used only if security tooling needs CVE-feed/package updates — optional, see R33); static route `10.40.64.0/20, 10.40.80.0/20 → TGW attachment` (Data subnets of the App/Data VPC only — the migration runner cannot reach the App subnet, ALB, or any other App/Data VPC tier).
- Mgmt-endpoints subnets (A, B): local VPC route only, same PrivateLink pattern as the App/Data VPC.
- Mgmt-egress subnets (A, B): host the optional NAT Gateway; default route to IGW.
- TGW-attach subnets (A, B): dedicated, as above.

**Transit Gateway route tables (least privilege, CIDR-scoped — not "any-to-any"):** the App-VPC-side TGW route table only advertises the Mgmt VPC's two tooling-subnet CIDRs (`10.41.0.0/24`, `10.41.16.0/24`) into the App/Data VPC's Data-subnet route table; the Mgmt-VPC-side TGW route table only advertises the App/Data VPC's two Data-subnet CIDRs (`10.40.64.0/20`, `10.40.80.0/20`) into the Mgmt VPC's tooling-subnet route table. No other subnet pair is reachable across the TGW — the App subnet, Ingress subnet, Firewall subnet, and Endpoints subnet of either VPC have no TGW route at all. This is enforced at the route-table layer, not only by security groups, so a misconfigured SG cannot accidentally open a path that doesn't exist in routing.

**Human-operator management access (unchanged from first draft, ADR-4 retained):** SSM Session Manager still reaches Fargate tasks directly in the App subnet via the App/Data VPC's own `ssm`/`ssmmessages`/`ec2messages` interface endpoints (now in the dedicated Endpoints subnet rather than folded into the App subnet) — no bastion, no inbound port, same rationale as the first draft. The Management VPC's purpose is narrower and different: it exists for **CI/CD-to-database** connectivity (a machine workload, not a human operator), not as a general-purpose jump-host network.

**CIDR headroom:**
- App/Data VPC `10.40.0.0/16` (65,536 addresses). Used: two `/24` Ingress subnets, two `/24` Firewall subnets, two `/24` Endpoints subnets, two `/28` TGW-attach subnets, two `/20` App subnets, two `/20` Data subnets — roughly `2×256×3 + 2×16 + 2×4096×2 ≈ 18,000` addresses, under a third of the `/16`. Headroom (`10.40.96.0/20`–`10.40.240.0/20`, plus unused space between the small subnets) remains for a third AZ, a dedicated human-operator management subnet if a future compliance requirement demands network-level isolation (ADR-4's deferred option), or additional endpoint types.
- Management/Shared-Services VPC `10.41.0.0/16`. Used: two `/24` tooling subnets, two `/24` endpoints subnets, two `/24` egress subnets, two `/28` TGW-attach subnets — a small fraction of the `/16`, deliberately over-provisioned relative to its current single-purpose workload so a second CI/CD tool, a bastion-less break-glass host, or a centralized logging aggregator can be added later without re-carving the VPC. Headroom (`10.41.32.0/19` and up) is reserved for exactly that.
- **Why `10.41.0.0/16` and not a `/20` or smaller:** matching the App/Data VPC's `/16` sizing keeps the two VPCs' CIDR blocks non-overlapping by a wide margin (no risk of a future third VPC's CIDR colliding with either), and keeps room for a second TGW attachment (e.g., a future staging VPC peered the same way) without renumbering.

### 2.4 Ingress/Egress tier detail

Zoomed view of the App/Data VPC's ingress and egress path per AZ, mirroring the reference diagram's separate "Ingress / Firewall / Endpoints" boxed groups.

```mermaid
flowchart LR
    subgraph Inbound["Inbound path (user traffic)"]
        direction TB
        Browser2["Trader browser"] -->|443| WAF["AWS WAF\nmanaged rule groups"]
        WAF --> CFdist["CloudFront distribution"]
        CFdist -->|443, origin custom header| ALBnode["ALB — Ingress subnet\n(public, 2 AZ)"]
        ALBnode -->|8000| FargateNode["ECS Fargate task\n(App subnet)"]
    end

    subgraph Outbound["Outbound path (app egress — firewall-filtered)"]
        direction TB
        FargateNode2["ECS Fargate task\n(App subnet)"] -->|443, default route| NGFWnode["AWS Network Firewall endpoint\n(Firewall subnet)\nstateful rule group:\nallow TLS SNI = openrouter.ai\nallow TLS SNI = api.massive.io (example)\ndeny all other 443/80"]
        NGFWnode -->|allowed only| NATnode["NAT Gateway\n(co-located in Firewall subnet)"]
        NATnode --> IGWnode["Internet Gateway"]
        IGWnode --> ORnode["OpenRouter"]
        IGWnode --> MKnode["Massive / Polygon.io"]
    end

    subgraph PrivateLinkPath["Control-plane path (no internet)"]
        direction TB
        FargateNode3["ECS Fargate task"] -.->|PrivateLink, 443| EPnode["Interface Endpoints\n(Endpoints subnet):\nECR api/dkr, Secrets Manager,\nCloudWatch Logs, SSM family, KMS"]
        FargateNode3 -.->|S3 Gateway route| S3node["S3 (ECR layers, logs, backups)"]
    end
```

**Cost/design note on NAT+firewall co-location:** AWS waives standard NAT Gateway hourly and data-processing charges when the NAT Gateway sits in the same subnet and network path as an AWS Network Firewall endpoint, to avoid double-billing the same bytes (`AWS Network Firewall pricing page, retrieved 2026-10-16`). The design above exploits this by co-locating NAT and the firewall endpoint in the same Firewall subnet per AZ — so the cost table in §6 does **not** double-count NAT Gateway data processing on top of Network Firewall data processing for the App/Data VPC's egress path.

### 2.5 Management zone detail

```mermaid
flowchart TB
    subgraph MgmtDetail["Management/Shared-Services VPC detail (per AZ)"]
        direction TB
        GH2["GitHub Actions\n(OIDC federation, external)"] -->|AWS API: ecs:RunTask\nover public AWS API, IAM-governed, no VPC hop| RunnerNode["CI/CD migration runner\nECS Fargate task\n(Mgmt-tooling subnet)\nruns on deploy only, not always-on"]
        RunnerNode -->|pulls image| ECRpull["ECR (via Mgmt VPC's own\necr.api / ecr.dkr endpoints\n+ S3 Gateway Endpoint for layers)"]
        RunnerNode -->|reads DB creds| SecretsNode["Secrets Manager\n(via Mgmt VPC endpoint)"]
        RunnerNode ==>|TCP 5432 TLS, via TGW,\nscoped route: Data subnets only| TGWnode2["Transit Gateway"]
        TGWnode2 ==> DataSubnetNode["App/Data VPC\nData subnet\n(RDS PostgreSQL)"]
        RunnerNode -.->|logs| CWnode["CloudWatch Logs\n(via Mgmt VPC endpoint)"]
        SecTool["Security tooling\n(optional: vuln scanner)\nMgmt-tooling subnet"] -->|optional, CVE feed updates| MgmtNATnode["Mgmt NAT Gateway\n(optional)"]
        MgmtNATnode --> MgmtIGWnode["IGW (mgmt VPC)"]
    end
```

**Why the migration runner is "on-demand," not always-on:** it is an ECS Fargate task launched by the CI/CD pipeline via `ecs run-task` only during a deploy (to run `alembic upgrade head` or equivalent against RDS before/after the app-tier rolling deploy), then exits. This keeps the Mgmt VPC's compute cost near zero outside deploy windows and avoids a permanently-running workload that would need its own HA/patching story.

---

## 3. Core component breakdown

| Component | Choice | Why (NFR or principle it serves) | Alternative | Framework reference |
|---|---|---|---|---|
| API gateway / edge | CloudFront + AWS WAF in front of an internet-facing ALB | CDN caches static Next.js assets, terminates far-edge TLS, and WAF filters common web exploits before they reach compute — standard AWS Well-Architected Security pillar pattern | ALB alone (no CDN/WAF) | AWS Well-Architected: Security pillar |
| **Egress firewall** | **AWS Network Firewall, stateful, domain allow-list, dual-AZ** | Contains exfiltration/SSRF risk by permitting app-tier egress only to OpenRouter and Massive domains — a control WAF and security groups cannot express (SG can allow/deny by IP/port, not by TLS SNI/domain) | No egress firewall (security-group-only `0.0.0.0/0:443` egress, as in the first draft) | ADR-6; `AWS Network Firewall pricing, retrieved 2026-10-16` |
| **Firewall policy centralization** | **Not deployed: AWS Firewall Manager** | Single-account design has no multi-account/Organizations surface for Firewall Manager to centrally propagate policy across; one WAF Web ACL + one Network Firewall policy, version-controlled in IaC, achieves the same outcome at this scale | AWS Firewall Manager (multi-account) | ADR-7 |
| **Internal connectivity** | **AWS Transit Gateway, single TGW, 2 VPC attachments** | Narrow, justified need: CI/CD-triggered DB migrations must reach RDS without exposing it to the internet or granting the app tier's SG wider trust; also the attachment point for a future second-environment VPC | VPC peering (point-to-point, no longer the standard pattern once a third VPC is anticipated); no second VPC at all (keeps CI/CD migrations running from inside the App/Data VPC's own App subnet instead) | ADR-5 |
| **Partner/internal API surface** | **Not deployed: Amazon API Gateway** | SSE's long-lived connection is incompatible with API Gateway's capped integration timeout; no partner/API-client persona exists in the PRD to justify a second ingress surface | Amazon API Gateway (REGIONAL, VPC Link to an internal NLB) — named as the scaling path if a future partner API requirement is approved | ADR-8; AWS API Gateway quotas documentation, retrieved 2026-10-16 |
| Compute | ECS Fargate (2 services: frontend, backend, or 1 combined task if Next.js is server-rendered behind the same FastAPI origin as v1) | No cluster/node management, scales per-task, fits solo/small-team ops capacity (constitution Principle VII); SSE's long-lived connections are tolerated fine by Fargate tasks behind an ALB with raised idle timeout | EKS Fargate or EKS/EC2 | AWS reference diagram used EKS Fargate for a much larger multi-account estate — rejected here as disproportionate (ADR-1) |
| Storage (object) | S3 (for app build artifacts, ALB/CloudFront access logs, DB backups export if needed, ECR image layers), reached via S3 Gateway Endpoint from both VPCs | Durable, cheap, standard AWS pattern for logs/artifacts; Gateway Endpoint is free and keeps this traffic off the NAT/firewall path entirely | EFS | — |
| Database | Amazon RDS for PostgreSQL, Multi-AZ | Matches v1's already-relational, `user_id`-keyed schema; strong ACID semantics preserve constitution Principle IV's atomicity guarantee in a networked multi-writer context; Multi-AZ meets the A2 availability target without Aurora's added operational surface | Aurora PostgreSQL (Serverless v2 or provisioned) | ADR-2; AWS Databases reference |
| Caching | ElastiCache for Redis (single replication group, 2 nodes across the 2 AZs) | Shares the latest price tick and (optionally) session/rate-limit state across all Fargate app-tier tasks, so every task's SSE stream reflects the same price cache without re-polling Massive/the simulator per task | No cache — each Fargate task runs its own in-process price simulator/poller independently | ADR-3 |
| Messaging | None introduced | SSE is one-directional server push; EventSource re-connects on drop; no bidirectional or durable queuing requirement exists in the product (idea.md §6) — adding SNS/SQS/Kafka here would be over-engineering for the NFR baseline (`ASSUMPTION A6`) | Amazon SNS/SQS fan-out for price ticks | Multi-cloud-architect design-patterns reference: avoid broker introduction without a durability or fan-out requirement that justifies it |

### 3.1 Cloud resource inventory

| # | Resource | Service / SKU | Region / zone | Network placement (VPC, subnet, CIDR) | Size and count | Scaling and HA | IaC module | Basis |
|---|---|---|---|---|---|---|---|---|
| R1 | Edge CDN | Amazon CloudFront distribution | Global edge, origin in ap-southeast-1 | N/A (edge service, origin = ALB) | 1 distribution | Globally distributed, no scaling action needed | `modules/edge/cloudfront` | `ASSUMPTION A2` |
| R2 | Web ACL | AWS WAF v2 (regional, associated to ALB) | ap-southeast-1 | Attached to ALB | 1 Web ACL, managed rule groups (Core, Known Bad Inputs, IP reputation) | N/A (managed service) | `modules/edge/waf` | AWS Well-Architected Security pillar |
| R3 | Load balancer | Application Load Balancer, internet-facing | ap-southeast-1a/1b | App/Data VPC, Ingress subnets A/B, `10.40.0.0/24` / `10.40.16.0/24` | 1 ALB, 2 target groups (frontend, backend `/api/*`) | Spans 2 AZs; auto; idle timeout raised to 90s+ for SSE | `modules/ingress/alb` | brief NFR: SSE idle-timeout handling |
| R4 | NAT Gateway A | NAT Gateway, co-located with Network Firewall endpoint | ap-southeast-1a | App/Data VPC, Firewall subnet A, `10.40.1.0/24` | 1 | Per-AZ (no cross-AZ failover by design — ADR-4 lineage) | `modules/ingress/nat` | `ASSUMPTION A2` |
| R5 | NAT Gateway B | NAT Gateway, co-located with Network Firewall endpoint | ap-southeast-1b | App/Data VPC, Firewall subnet B, `10.40.17.0/24` | 1 | Per-AZ | `modules/ingress/nat` | `ASSUMPTION A2` |
| R6 | Internet Gateway (App/Data VPC) | IGW | ap-southeast-1 (regional) | Attached to App/Data VPC | 1 | N/A | `modules/network/igw` | — |
| R7 | App/Data VPC | Amazon VPC | ap-southeast-1 | `10.40.0.0/16` | 1 | N/A | `modules/network/vpc` | `ASSUMPTION A3`, `A4` |
| R8 | Ingress subnets | VPC subnet ×2 | 1a, 1b | `10.40.0.0/24`, `10.40.16.0/24` | 2 | N/A | `modules/network/subnets` | §2.3 |
| R9 | App subnets | VPC subnet ×2 | 1a, 1b | `10.40.32.0/20`, `10.40.48.0/20` | 2 | N/A | `modules/network/subnets` | §2.3 |
| R10 | Data subnets | VPC subnet ×2 | 1a, 1b | `10.40.64.0/20`, `10.40.80.0/20` | 2 | N/A | `modules/network/subnets` | §2.3 |
| **R11a** | **Firewall subnets** | **VPC subnet ×2** | **1a, 1b** | **`10.40.1.0/24`, `10.40.17.0/24`** | **2** | **N/A** | `modules/network/subnets` | **§2.3, A9** |
| **R11b** | **Endpoints subnets (App/Data VPC)** | **VPC subnet ×2** | **1a, 1b** | **`10.40.4.0/24`, `10.40.20.0/24`** | **2** | **N/A** | `modules/network/subnets` | **§2.3** |
| **R11c** | **TGW-attach subnets (App/Data VPC)** | **VPC subnet ×2** | **1a, 1b** | **`10.40.8.0/28`, `10.40.24.0/28`** | **2** | **N/A** | `modules/network/subnets` | **§2.3, A8** |
| R11 | VPC interface endpoints (App/Data VPC) | PrivateLink endpoints: ECR (api, dkr), Secrets Manager, CloudWatch Logs, SSM (ssm, ssmmessages, ec2messages), **KMS** | ap-southeast-1a/1b | Endpoints subnets A/B (`10.40.4.0/24`/`10.40.20.0/24`) | **8 endpoint types × 2 AZ = 16 ENIs** | HA across both AZs | `modules/network/endpoints` | Keeps management/control-plane traffic off NAT; AWS reference diagram pattern |
| **R11d** | **S3 Gateway Endpoint (App/Data VPC)** | **VPC Gateway Endpoint (route-table entry, no ENI, no hourly charge)** | **ap-southeast-1** | **App, Data, Ingress, Firewall route tables** | **1** | **N/A (gateway endpoint, regional)** | `modules/network/endpoints` | **Free; required for ECR image-layer pulls (S3-backed) and log/backup export** |
| R12 | ECS cluster | Amazon ECS (Fargate) | ap-southeast-1 | N/A (control plane); tasks run in R9 | 1 cluster | N/A | `modules/compute/ecs-cluster` | ADR-1 |
| R13 | Frontend/backend service | ECS Fargate service (combined task: Next.js served by/alongside FastAPI on one origin, matching v1's single-origin pattern) | ap-southeast-1a/1b | App subnets A/B | 2 tasks baseline, 0.5 vCPU/1GB each at minimum; task size reassessed once real load is measured | Service autoscaling 2–20 tasks on CPU >60% and ALB request count per target; min 1 task per AZ | `modules/compute/ecs-service-app` | `ASSUMPTION A1` |
| R14 | Container registry | Amazon ECR | ap-southeast-1 | N/A (regional service, pulled via R11 endpoint + R11d S3 gateway) | 1 repo per image (frontend, backend, or combined) | N/A | `modules/cicd/ecr` | — |
| R15 | Database | Amazon RDS for PostgreSQL 16, Multi-AZ | ap-southeast-1a (primary) / 1b (standby) | Data subnets A/B, `10.40.64.0/20` / `10.40.80.0/20` | `db.t4g.medium` baseline (2 vCPU, 4GB), 100GB gp3 storage | Multi-AZ synchronous standby; read replica is a scaling-path option, not built now | `modules/data/rds-postgres` | `ASSUMPTION A1`, `A2` |
| R16 | Cache | Amazon ElastiCache for Redis 7 | ap-southeast-1a/1b | Data subnets A/B | `cache.t4g.small` ×2 nodes (1 primary + 1 replica) | Multi-AZ replication group with automatic failover | `modules/data/elasticache` | ADR-3 |
| R17 | Secrets | AWS Secrets Manager (DB credentials, OpenRouter API key, Massive API key, JWT signing key) | ap-southeast-1 | N/A (accessed via R11 endpoint, or R34 from Mgmt VPC) | 4 secrets | Automatic rotation enabled for RDS credential secret | `modules/security/secrets` | constitution Principle II/IV carryover |
| R18 | Encryption keys | AWS KMS (CMK for RDS, ElastiCache, Secrets Manager, S3, CloudWatch Logs) | ap-southeast-1 | N/A | 1–2 CMKs | N/A | `modules/security/kms` | AWS Well-Architected Security pillar |
| R19 | Identity | IAM roles (ECS task execution role, ECS task role scoped to Secrets Manager/CloudWatch, CI/CD deploy role, **migration-runner task role scoped only to RDS network path + its own secret**) + IAM Identity Center for human AWS console access | Account-wide | N/A | ~5 roles | N/A | `modules/security/iam` | Least privilege |
| R20 | Observability | CloudWatch Log Groups (app logs, ALB access logs, **Network Firewall flow/alert logs**), CloudWatch Alarms (CPU, 5xx rate, RDS CPU/storage, Fargate task count, **Network Firewall denied-flow rate**), CloudWatch Dashboard | ap-southeast-1 | N/A | 1 dashboard, ~10 alarms | N/A | `modules/observability/cloudwatch` | — |
| R21 | Audit | AWS CloudTrail (management + data events for S3/Secrets Manager), Amazon GuardDuty | Account/region | N/A | 1 trail, GuardDuty enabled | N/A | `modules/security/audit` | AWS Well-Architected Security pillar |
| R22 | Backup | AWS Backup plan covering RDS (daily, 7-day retention aligned to RPO target) | ap-southeast-1 | N/A | 1 plan | N/A | `modules/data/backup` | NFR §1 durability target |
| R23 | Management access (human operator) | AWS Systems Manager Session Manager (no bastion EC2, no inbound SSH/RDP security group rule anywhere in either VPC) | ap-southeast-1 | Reaches tasks in R9 via R11 endpoints (App/Data VPC only — operators do not need Mgmt VPC access via this path) | N/A | N/A | `modules/management/ssm` | brief: "prefer SSM Session Manager" |
| R24 | CI/CD orchestration | GitHub Actions with OIDC federation to an IAM deploy role (no long-lived AWS keys in CI) pushing images to R14 and triggering ECS service deploys + the migration runner | External (GitHub) + account-side IAM role | N/A | 1 OIDC provider, 2 deploy roles (app deploy, migration-runner invoke) | N/A | `modules/cicd/github-oidc` | Avoids storing AWS static credentials |
| R25 | DNS | Amazon Route 53 hosted zone for the app's public domain, pointed at CloudFront | Global | N/A | 1 hosted zone | N/A | `modules/edge/dns` | — |
| **R26** | **Network Firewall** | **AWS Network Firewall, stateful rule group (domain allow-list), 1 firewall policy** | **ap-southeast-1a/1b** | **Firewall subnets A/B, `10.40.1.0/24` / `10.40.17.0/24`** | **1 firewall resource, 2 AZ endpoints** | **Dual-AZ; endpoint-per-AZ, no cross-AZ failover needed (each AZ self-contained)** | `modules/security/network-firewall` | **ADR-6, A9** |
| **R27** | **Transit Gateway** | **AWS Transit Gateway, 1 TGW, 2 VPC attachments, 2 TGW route tables** | **ap-southeast-1 (regional)** | **Attached via R11c (App/Data VPC) and R30 (Mgmt VPC) TGW-attach subnets** | **1 TGW, 2 attachments** | **AWS-managed HA; attachment is per-AZ-redundant by design (2 subnets per attachment)** | `modules/network/transit-gateway` | **ADR-5, A8** |
| **R28** | **Management/Shared-Services VPC** | **Amazon VPC** | **ap-southeast-1** | **`10.41.0.0/16`** | **1** | **N/A** | `modules/network/vpc` | **ADR-5, A8** |
| **R29** | **Mgmt VPC subnets** | **VPC subnet ×8 (tooling, endpoints, egress, tgw-attach × 2 AZ)** | **1a, 1b** | **`10.41.0.0/24`, `10.41.4.0/24`, `10.41.8.0/24`, `10.41.12.0/28`, `10.41.16.0/24`, `10.41.20.0/24`, `10.41.24.0/24`, `10.41.28.0/28`** | **8** | **N/A** | `modules/network/subnets` | **§2.3** |
| **R30** | **Mgmt VPC Internet Gateway + NAT Gateway (optional)** | **IGW ×1, NAT Gateway ×1 (single-AZ, not dual — see cost note §6)** | **ap-southeast-1a** | **Mgmt-egress subnet A, `10.41.8.0/24`** | **1 IGW, 1 NAT** | **Single-AZ; outage degrades only optional security-tooling updates, not CI/CD migrations (which don't need internet egress — see §2.5)** | `modules/ingress/nat` | **A8; cost trade-off, §6** |
| **R31** | **Mgmt VPC interface endpoints** | **PrivateLink endpoints: SSM (ssm, ssmmessages, ec2messages), Secrets Manager, ECR (api, dkr), CloudWatch Logs, KMS** | **ap-southeast-1a/1b** | **Mgmt-endpoints subnets A/B** | **7 endpoint types × 2 AZ = 14 ENIs** | **HA across both AZs** | `modules/network/endpoints` | **Mirrors R11 pattern for the Mgmt VPC** |
| **R32** | **Mgmt VPC S3 Gateway Endpoint** | **VPC Gateway Endpoint** | **ap-southeast-1** | **Mgmt-tooling, Mgmt-endpoints route tables** | **1** | **N/A** | `modules/network/endpoints` | **Free; ECR image-layer pulls for the migration runner** |
| **R33** | **CI/CD migration runner** | **ECS Fargate task, on-demand (`ecs run-task`, not a standing service)** | **ap-southeast-1a (primary), 1b (failover capacity)** | **Mgmt-tooling subnets A/B** | **0.25 vCPU / 0.5GB, 1 task per deploy** | **No standing capacity; launched per deploy, exits on completion** | `modules/cicd/migration-runner` | **ADR-5** |
| **R34** | **API Gateway** | **Not deployed** | **N/A** | **N/A** | **N/A** | **N/A** | **N/A** | **ADR-8 — explicit non-deployment, traced for reviewer completeness** |
| **R35** | **AWS Firewall Manager** | **Not deployed** | **N/A** | **N/A** | **N/A** | **N/A** | **N/A** | **ADR-7 — explicit non-deployment, traced for reviewer completeness** |

### 3.2 Software architecture

The application-tier software architecture is **the same logical application as v1**, re-platformed onto networked infrastructure; constitution Principle II (one shared validation path) is carried into this design unchanged — hosting changes *where* the code runs, not the shared-validation guarantee. This revision adds exactly one new software-adjacent concern: a **database-migration runner** script/entrypoint (not a new application module — it's an operational script, `alembic upgrade head` or equivalent, packaged as a thin wrapper around the same backend's ORM models) that runs in the Mgmt VPC's on-demand ECS task, invoked by CI/CD before/after each app-tier deploy.

- **Layers and modules:** unchanged from v1 at the application layer — `frontend/` (Next.js) calls `backend/` (FastAPI) exclusively via `/api/*` and `/api/stream/*`, same-origin, behind the ALB/CloudFront edge. The backend retains its existing module boundaries: market-data abstraction (simulator/Massive, reading/writing a shared ElastiCache-backed cache), portfolio/trade execution (against Postgres via an ORM/connection pool), chat/LLM integration (LiteLLM → OpenRouter → Cerebras), and the auth/session module (out of design scope per A5). The migration runner reuses the backend's ORM model definitions as a library import — it is not a separate codebase with its own schema knowledge.
- **Services and boundaries:** one deployable application unit (the combined frontend+backend container) plus one operational unit (the migration runner), which is intentionally never user-facing and has no inbound network path from anything except the CI/CD pipeline's IAM-governed `ecs:RunTask` call.
- **Data model:** unchanged table set from v1, already `user_id`-keyed. Constitution Principle IV carries over as a hard requirement: trade execution MUST remain atomic — a single Postgres `BEGIN...COMMIT` transaction wrapping all four writes.
- **Cross-cutting:** configuration via environment variables injected from Secrets Manager at ECS task startup (both the app task and the migration-runner task); structured JSON logging to stdout, shipped to CloudWatch Logs; the uniform `{"error": "..."}` response convention (constitution Principle II) is unchanged.
- **Tech stack:** Next.js + FastAPI unchanged; Postgres driver (SQLAlchemy/asyncpg); `redis-py` for ElastiCache; an auth library (provider TBD, see Gaps); Alembic (or equivalent) for the migration runner. LiteLLM → OpenRouter → Cerebras unchanged (ADR-008 not under review here).

```mermaid
flowchart TB
    subgraph FargateTask["ECS Fargate task (combined container, App/Data VPC)"]
        direction TB
        AuthMW["Auth middleware\n(session/JWT validation)"]
        FE2["Next.js layer"]
        API["FastAPI /api/* routes"]
        VAL["Shared validation module\n(trade + watchlist rules)"]
        MKT["Market-data abstraction\n(simulator / Massive)"]
        LLM["LLM integration\n(LiteLLM -> OpenRouter -> Cerebras)"]
        SSEMod["SSE stream handler"]
    end

    subgraph RunnerTask["Migration runner task (Mgmt VPC, on-demand)"]
        MigrationScript["Alembic migration entrypoint\n(imports backend ORM models as a library)"]
    end

    AuthMW --> API
    FE2 --> API
    API --> VAL
    API --> LLM
    LLM --> VAL
    API --> SSEMod
    SSEMod --> MKT
    VAL --> DBConn[(Postgres connection pool)]
    MKT --> CacheConn[(Redis client)]
    MigrationScript -.->|via TGW, same schema| DBConn
```

---

## 4. Data flow and security architecture

```mermaid
sequenceDiagram
    participant Browser
    participant CF as CloudFront+WAF
    participant ALB
    participant App as Fargate Task (FastAPI)
    participant DB as RDS Postgres
    participant Cache as ElastiCache Redis

    Browser->>CF: POST /api/portfolio/trade (session cookie/JWT)
    CF->>ALB: forward (TLS)
    ALB->>App: forward (TLS to target, HTTP internally)
    App->>App: Validate session (auth middleware)
    App->>DB: BEGIN; debit/credit cash, upsert position, append trade, write snapshot; COMMIT
    DB-->>App: commit ack
    App->>Cache: (optional) refresh cached latest price used for fill
    App-->>ALB: 200 {trade result} or 400 {"error": "..."}
    ALB-->>CF: forward
    CF-->>Browser: response
```

| Layer | Control |
|---|---|
| Identity and access (least privilege) | IAM roles per ECS task (app execution role vs app task role vs migration-runner task role, all separated); task role scoped only to its own Secrets Manager secrets/CloudWatch Logs. Human AWS console access via IAM Identity Center, not long-lived IAM users. |
| Service to service (mTLS / workload identity) | ALB-to-task traffic stays inside the VPC on a private ENI; TLS termination at ALB with optional re-encryption to target group (hardening option, see Gaps). App-to-RDS and app-to-Redis both use TLS. Migration-runner-to-RDS over TGW also uses TLS (`sslmode=require`), same as the app tier. |
| Network (zero trust, segmentation) | Four-tier SG model in the App/Data VPC: ALB SG allows 443 from `0.0.0.0/0` (via WAF/CloudFront); App SG allows inbound only from ALB SG on 8000; Data SG (RDS, Redis) allows inbound only from App SG on 5432/6379 **plus the Mgmt VPC's migration-runner SG on 5432 only**; Firewall/Endpoints subnets have no compute, SG rules limited to the Network Firewall and endpoint ENIs themselves. The Mgmt VPC's tooling SG allows no inbound at all (CI/CD invokes it via the AWS API plane, not a network connection) and egress only to the TGW CIDR (RDS) and to its own endpoint ENIs. **TGW route tables, not just security groups, enforce which subnet pairs can reach each other at all** (§2.3) — defense in depth beyond SG misconfiguration. **Network Firewall adds a domain-level allow-list on top of the SG/NACL IP-and-port model** — the first network-layer control in this design that can distinguish "HTTPS to OpenRouter" from "HTTPS to anywhere." |
| Secrets | All credentials/API keys in Secrets Manager, injected as task-definition secrets (both the app task and the migration-runner task); RDS master credential rotation enabled. |
| Data (encryption, classification) | KMS-encrypted at rest for RDS/ElastiCache/S3 (CMK); TLS 1.2+ enforced in transit everywhere, including across the TGW. Tenant isolation (`user_id` scoping) is the actual sensitive boundary, enforced by the auth layer. |
| Detection and audit | GuardDuty + CloudTrail always-on, both VPCs; CloudWatch Alarms on anomalous RDS connections, 4xx/5xx spikes, Fargate task failures, **and Network Firewall denied-flow rate (a spike suggests either a misconfigured allow-list or a compromised task attempting unauthorized egress)**. |

### 4.2 Network traffic

| Flow | From | To | Protocol/port | Direction | Encryption | Auth | Allowed by | Peak volume | Basis |
|---|---|---|---|---|---|---|---|---|---|
| F1 | Internet browsers | CloudFront+WAF | HTTPS 443 | Inbound | TLS 1.2+ | Session cookie/JWT | WAF Web ACL + rate-based rule | ~2,000 concurrent SSE + REST bursts | A1 |
| F2 | CloudFront | ALB, Ingress subnets A/B | HTTPS 443 | Inbound | TLS 1.2+ | Custom origin header secret | ALB SG: allow 443 from CloudFront prefix list only | Same as F1 | — |
| F3 | ALB | Fargate tasks, App subnets A/B | HTTP 8000 | Inbound | Plaintext inside VPC (hardening option noted) | ALB health check/target group | App SG: allow 8000 from ALB SG only | Same as F1, fanned out | — |
| F4 | Fargate tasks | RDS Postgres, Data subnets A/B | TCP 5432 | East-west | TLS (`sslmode=require`) | DB credential from Secrets Manager + per-tenant row scoping | Data SG: allow 5432 from App SG only | Low tens QPS avg, bursts on trades | A1 |
| F5 | Fargate tasks | ElastiCache Redis | TCP 6379 | East-west | TLS in-transit | Redis AUTH token from Secrets Manager | Data SG: allow 6379 from App SG only | ~4,000 cache reads/sec | A1, A6 |
| **F6a** | **Fargate tasks** | **Network Firewall endpoint, Firewall subnets A/B** | **HTTPS 443** | **Egress** | **TLS 1.2+** | **n/a (network-layer inspection)** | **App subnet route table: default route to Firewall endpoint** | **Bursty chat; periodic Massive polling** | **A9** |
| **F6b** | **Network Firewall endpoint** | **NAT Gateway, same Firewall subnet** | **HTTPS 443, allow-listed domains only** | **Egress** | **TLS 1.2+ (pass-through, SNI-inspected)** | **Firewall policy: TLS-SNI allow-list = OpenRouter + Massive domains; deny all else** | **Network Firewall stateful rule group** | **Same as F6a, minus denied flows** | **ADR-6** |
| F6c | NAT Gateway | OpenRouter, Massive (internet) | HTTPS 443 | Egress | TLS 1.2+ | API key from Secrets Manager (application layer) | IGW route; NAT performs translation | Bursty chat; periodic Massive polling | idea.md §6,§9 |
| F7 | Fargate tasks | VPC interface endpoints (ECR, Secrets Manager, CW Logs, SSM, **KMS**), Endpoints subnets A/B | HTTPS 443 (PrivateLink) | Egress (mgmt) | TLS 1.2+ | IAM role via endpoint policy | Endpoint SG: allow 443 from App SG | Low | — |
| **F8** | **Fargate tasks / migration runner** | **S3 (ECR layers, logs, backups) via Gateway Endpoint** | **HTTPS 443, S3 API** | **Egress (mgmt), stays on AWS backbone** | **TLS 1.2+** | **IAM role via endpoint/bucket policy** | **Gateway endpoint route-table prefix-list entry** | **Bursty on deploys** | **R11d, R32** |
| F9 (operator) | SSM operator | Fargate task via ECS Exec | SSM data channel 443 | Inbound, operator-initiated | TLS 1.2+ | IAM Identity Center + IAM policy, MFA required | No SG inbound port opened; IAM-governed | Occasional | brief |
| F10 (replication) | RDS primary | RDS standby | Postgres sync replication | East-west (HA) | TLS (AWS-managed) | AWS-managed | Managed by RDS | Continuous, low | AWS docs |
| F10b (backup) | RDS/ElastiCache | AWS Backup | Internal backplane | Egress (backup) | AWS-managed | AWS service role | AWS Backup IAM role | Daily, ~100GB | NFR §1 |
| **F9 (CI/CD invoke)** | **GitHub Actions (external, OIDC)** | **`ecs:RunTask` API, migration runner** | **AWS API over public endpoint, HTTPS 443** | **Inbound to AWS control plane, not to any VPC** | **TLS 1.2+** | **IAM OIDC role, scoped to one task definition** | **IAM policy on the deploy role** | **Once per deploy** | **R24, R33** |
| **F11** | **Migration runner, Mgmt-tooling subnets A/B** | **RDS Postgres, Data subnets A/B (App/Data VPC)** | **TCP 5432** | **East-west, inter-VPC via TGW** | **TLS (`sslmode=require`)** | **DB credential from Secrets Manager, scoped IAM task role** | **TGW route table (CIDR-scoped to Data subnets only) + Data SG allow 5432 from Mgmt-tooling SG** | **Brief burst, once per deploy** | **ADR-5, A8** |
| **F12** | **Migration runner** | **Mgmt VPC interface endpoints / S3 Gateway Endpoint** | **HTTPS 443 (PrivateLink / gateway route)** | **Egress (mgmt)** | **TLS 1.2+** | **IAM role via endpoint policy** | **Mgmt endpoint SG: allow 443 from Mgmt-tooling SG** | **Low, per-deploy** | **R31, R32** |
| **F13 (optional)** | **Security tooling, Mgmt-tooling subnet A** | **Internet (CVE feed)** | **HTTPS 443** | **Egress** | **TLS 1.2+** | **n/a** | **Mgmt-tooling route table: default route to Mgmt NAT (single-AZ)** | **Low, periodic** | **R30 — optional, cost-gated, see §6** |

---

## 5. Resilience and disaster recovery

| Failure | Design response | RTO | RPO |
|---|---|---|---|
| Instance/AZ loss (App/Data VPC) | ECS auto-replaces tasks; ALB routes around dead targets; 2-AZ app tier; Network Firewall and NAT Gateway are per-AZ (an AZ loss removes that AZ's egress path, but the other AZ's app tasks and firewall/NAT remain fully functional — no cross-AZ dependency to break) | < 5 min | 0 |
| Dependency outage (OpenRouter/Massive) | Simulator fallback; graceful user-visible error (Principle III) | N/A (degraded, not outage) | N/A |
| **Network Firewall misconfiguration (over-restrictive allow-list)** | **CloudWatch alarm on denied-flow rate spike; firewall policy is IaC-managed with a documented rollback (revert to previous policy version); the app's existing simulator-fallback behavior (above) means an LLM/market-data outage caused by an over-restrictive firewall degrades gracefully rather than hard-failing trades** | **< 15 min (policy rollback via IaC)** | **N/A** |
| **Transit Gateway or Mgmt VPC outage** | **No impact on the running application** — the TGW/Mgmt VPC path is used only during CI/CD deploys (F11); a TGW outage blocks a *new* deploy's database migration step but does not affect already-running Fargate tasks, RDS, or user traffic, which have no runtime dependency on the Mgmt VPC or TGW | **N/A for the running app; deploys pause until resolved** | **N/A** |
| Region loss | Not designed for — single-region per A4; named scaling path only | Out of scope | Out of scope |
| Data corruption/bad deploy | RDS PITR (7-day); ECS rolling/blue-green deploy with alarm-triggered rollback; **migration runner's own failure (e.g., a bad migration) blocks the app-tier deploy from proceeding — the CI/CD pipeline is ordered: migration runner must exit 0 before the app-tier ECS service update step runs** | ~10–30 min / <5 min | ≈5 min |

---

## 6. Trade-off matrix and cost

Summary: ECS Fargate and RDS Multi-AZ chosen for lowest operational complexity at this scale per constitution Principle VII; ElastiCache included to protect against Massive API rate limits once more than one app task runs; single-region accepted now with multi-region as the named scaling path; dual per-AZ NAT Gateways co-located with Network Firewall endpoints chosen over a single NAT Gateway or NAT instance for HA without self-managed patching; a second (Management/Shared-Services) VPC connected by Transit Gateway is added specifically for CI/CD-to-database access, not as a general-purpose second environment.

| Decision | Option A | Option B | Option C | Chosen | Why |
|---|---|---|---|---|---|
| Compute platform | ECS Fargate | EKS Fargate | EKS on EC2 | ECS Fargate | No cluster/control-plane ops burden; proportionate to solo/small-team capacity (Principle VII) |
| Database | RDS PostgreSQL Multi-AZ | Aurora PostgreSQL provisioned | Aurora Serverless v2 | RDS PostgreSQL Multi-AZ | Lower baseline cost and operational surface than Aurora at this scale |
| Cache | ElastiCache Redis | No cache | DynamoDB as cache | ElastiCache Redis | Shared price-tick visibility across tasks and Massive rate-limit protection |
| Region strategy | Single-region, 2 AZ | Active-passive multi-region | Active-active multi-region | Single-region, 2 AZ | Matches A4; multi-region adds 70-150% cost with no named DR requirement yet |
| NAT strategy | NAT Gateway ×2 (per-AZ, co-located with firewall) | NAT Gateway ×1 (shared) | Self-managed NAT instance | NAT Gateway ×2 | HA without self-managed patching; single NAT is a cross-AZ single point of failure |
| **Egress firewall** (Cost / Latency / Op. complexity) | **AWS Network Firewall, dual-AZ (~$580-650/mo, +~1-3ms per flow, +1 managed service to tune)** | **AWS Network Firewall, single-AZ (~$290-330/mo, +1-3ms, loses one AZ's egress inspection on that AZ's loss — app still runs, only that AZ's chat/quote calls fail until failover)** | **No firewall — SG-only egress (0.0.0.0/0:443), as first draft (~$0 added, 0ms added, 0 new services)** | **Dual-AZ (A)**, with single-AZ (B) named as the explicit cost-reduction lever | A2's production-HA stance and the real (if narrow) SSRF/exfiltration containment value justify the cost at this NFR baseline; flagged to the user as the single largest cost delta in this revision — see Gap Q9 |
| **Internal connectivity (TGW vs. alternatives)** (Cost / Latency / Op. complexity) | **Transit Gateway + 2nd VPC (~$75-90/mo TGW + ~$35-50/mo optional Mgmt NAT, +1 managed hop ~1-2ms, +1 VPC to operate)** | **VPC peering, 2nd VPC, no TGW (~$0 TGW cost, same VPC count, but doesn't scale to a 3rd VPC without a peering mesh)** | **No 2nd VPC — migration runner runs inside the App/Data VPC's own App subnet (~$0 added, 0 new network hops, but the CI/CD-triggered migration task now shares a subnet/SG boundary with user-facing app tasks)** | **TGW + 2nd VPC (A)** | Matches the reference-diagram-faithful segmentation the user asked for; narrow, justified need (A8) rather than general-purpose multi-account sprawl — see ADR-5 |
| **API Gateway** (Cost / Latency / Op. complexity) | **Add API Gateway (REGIONAL) in front of ALB for all traffic (~$10-50/mo at this volume, but breaks SSE at the 29-second integration-timeout ceiling)** | **Add API Gateway only for a future partner surface, VPC Link to internal NLB (~$10-20/mo, no SSE impact since `/api/stream/*` stays on ALB)** | **No API Gateway at all — ALB is the sole ingress** | **No API Gateway (C)** now; Option B is the named scaling path if a partner/API-client requirement is approved | ADR-8 — technical incompatibility with SSE plus no named requirement |
| **Firewall Manager** (Cost / Op. complexity) | **Deploy Firewall Manager (requires AWS Organizations, ~$0 direct service cost but requires a multi-account structure to administer)** | **Do not deploy — manage WAF/Network Firewall policy directly in IaC** | — | **Do not deploy (B)** | ADR-7 — single account has no multi-account surface for FMS to centralize policy across |

### Cost of the recommended option

| Item | Sizing | Estimate/month (USD) | Basis |
|---|---|---|---|
| ECS Fargate (app) | ~3 tasks avg, 0.5 vCPU/1GB, scaling 2–20 | $55–110 | A1; AWS Fargate pricing structure |
| **ECS Fargate (migration runner)** | **0.25 vCPU/0.5GB, on-demand, ~1 run/deploy, assume ~20 deploys/month × 5 min each** | **$1–3** | **R33 — negligible, on-demand only** |
| RDS PostgreSQL Multi-AZ | `db.t4g.medium`, 100GB gp3 | $140–180 | A1/A2 |
| ElastiCache Redis | `cache.t4g.small` ×2 | $50–75 | A6 |
| NAT Gateway ×2 (App/Data VPC) | Hourly + data processing **waived** where co-located with Network Firewall (see §2.4 cost note) | $0–20 | AWS Network Firewall pricing page, retrieved 2026-10-16 — NAT charges waived when co-located; small residual for any traffic path not inspected by the firewall |
| **AWS Network Firewall** | **2 endpoints (dual-AZ) × $0.395/hr + data processing $0.065/GB (US pricing proxy; verify ap-southeast-1 rate)** | **$580–650** | **AWS Network Firewall pricing, retrieved 2026-10-16 — dominant new cost driver, flagged in §0 and Gap Q9** |
| ALB | 1 ALB, moderate LCU | $25–40 | — |
| CloudFront + WAF | Moderate traffic | $20–40 | — |
| S3 | Logs/backups/artifacts | $3–8 | — |
| CloudWatch | Logs/metrics/alarms, **+Network Firewall flow logs** | $20–40 | — |
| Secrets Manager/KMS/GuardDuty/CloudTrail | Fixed + per-GB | $25–45 | — |
| Route 53 | 1 hosted zone | $1–3 | — |
| AWS Backup | RDS daily, 7-day retention | $10–20 | — |
| Data transfer out | Variable with user count | $30–100 | A1 |
| **VPC Interface Endpoints (App/Data VPC)** | **8 types × 2 AZ = 16 ENIs × ~$0.01/hr + data processing** | **$115–140** | **AWS PrivateLink pricing, retrieved 2026-10-16 — broken out explicitly this revision, was folded into general estimate before** |
| **VPC Interface Endpoints (Mgmt VPC)** | **7 types × 2 AZ = 14 ENIs × ~$0.01/hr + data processing** | **$100–125** | **AWS PrivateLink pricing, retrieved 2026-10-16** |
| **S3 Gateway Endpoints (both VPCs)** | **Free (no hourly charge for Gateway Endpoints)** | **$0** | **AWS PrivateLink pricing** |
| **Transit Gateway** | **2 attachments × $0.05/hr + data processing $0.02/GB, low volume (CI/CD-only traffic)** | **$75–90** | **AWS Transit Gateway pricing, retrieved 2026-10-16** |
| **Mgmt VPC NAT Gateway (optional, single-AZ)** | **1 NAT, security-tooling egress only — omit entirely if no security tooling is deployed** | **$0–40** | **R30 — explicitly optional; §6 lower-cost lever** |
| **Total** | | **≈$1,480–2,000/month** (vs. first draft's $640–950/month) | Dominant drivers, in order: **AWS Network Firewall (new, largest single line item)**, RDS Multi-AZ, VPC Interface Endpoints (both VPCs, newly broken out), Fargate compute, Transit Gateway — verify all region-specific figures against the AWS Pricing Calculator for `ap-southeast-1` before budget commitment; the Network Firewall figure in particular uses US-region pricing as a proxy and should be re-verified |

**Lower-cost alternative, stated explicitly (not silently applied):** dropping Network Firewall to single-AZ saves ~$290–325/month (total ≈$1,190–1,675/month); omitting it entirely (reverting to the first draft's SG-only egress model) saves the full ~$580–650/month (total ≈$900–1,350/month) but gives up domain-level egress control — this is the exact trade-off the matrix above makes explicit for the user to decide (Gap Q9).

---

## 7. Architecture Decision Records

### ADR-1: ECS Fargate over EKS for the app tier

**Status:** Proposed

**Context:** The app tier needs to run containerized Next.js + FastAPI workloads with horizontal autoscaling across 2 AZs, operated by a solo developer or small team with no dedicated platform/SRE function (constitution Principle VII).

**Decision:** Use ECS on Fargate (serverless container compute), not Kubernetes (EKS Fargate or EKS/EC2).

**Alternatives considered:**
- EKS Fargate — the pattern used in the enterprise reference diagram (`agent-docs/solution-architect/Sample-AWS-ArchitectureDiagram.jpg`), but that diagram describes a much larger, multi-account enterprise estate with dedicated platform tooling.
- EKS on EC2 — adds node-group patching/scaling management on top of Kubernetes control-plane complexity.

**Consequences:** No Kubernetes manifests, Helm charts, or control-plane upgrades to operate; ECS's simpler service/task-definition model is sufficient for 2 services at this scale. Trade-off: less portable to a non-AWS container platform later, and ECS has a smaller ecosystem of third-party operators than Kubernetes — accepted given no multi-cloud requirement exists.

### ADR-2: Amazon RDS for PostgreSQL (Multi-AZ) over Aurora

**Status:** Proposed

**Context:** v1's SQLite datastore must become a networked, multi-writer-safe relational database (ADR-003 in the v1 constitution names this exact migration as the thing v2 requires). The existing schema is already relational and `user_id`-keyed.

**Decision:** Use RDS for PostgreSQL with Multi-AZ deployment, not Aurora PostgreSQL (provisioned or Serverless v2).

**Alternatives considered:**
- Aurora PostgreSQL provisioned — faster failover (typically <30s vs RDS Multi-AZ's ~60-120s) and better read-scaling via Aurora Replicas, at a higher baseline cost and with Aurora-specific operational quirks.
- Aurora Serverless v2 — attractive for highly variable load, but adds cold-start/scaling-latency unknowns not justified at this NFR baseline (A1).

**Consequences:** Preserves standard PostgreSQL semantics and ACID guarantees needed for constitution Principle IV's trade-atomicity requirement, at the lowest operational and cost overhead. If read-heavy scaling or faster failover becomes necessary, migrating to Aurora PostgreSQL is a documented, non-disruptive upgrade path (same wire protocol).

### ADR-3: Introduce ElastiCache Redis as a shared price/session cache

**Status:** Proposed

**Context:** Once more than one Fargate task serves SSE connections, each task independently polling the Massive API or running its own simulator would multiply external API calls per tenant-facing tick and risk hitting Massive's rate limits (idea.md §6), and would let different tasks' SSE streams drift out of sync on price values.

**Decision:** Add a single ElastiCache for Redis replication group (2 nodes, Multi-AZ) as a shared cache that all app-tier tasks read the latest price tick from and (optionally) write session/rate-limit state to.

**Alternatives considered:**
- No cache (each task polls independently) — rejected: multiplies external API load linearly with task count and risks inconsistent prices across tasks.
- A message broker (SNS/SQS) for price fan-out — rejected (ASSUMPTION A6): SSE is one-directional, EventSource already handles reconnection, and no durable-delivery requirement exists.

**Consequences:** One additional managed service to operate and pay for (~$50-75/month), but removes the rate-limit and consistency risk that would otherwise scale with Fargate task count.

### ADR-4: No dedicated management subnet for human operators; SSM Session Manager over bastion

**Status:** Proposed

**Context:** The management zone needs a way for operators to reach into the app tier for debugging/ops without exposing inbound SSH/RDP, per the brief's explicit preference for AWS Systems Manager Session Manager. (This ADR covers *human-operator* access only; machine-to-machine CI/CD-to-database access is covered separately by ADR-5, which does introduce a second VPC for that distinct purpose.)

**Decision:** Fold human-operator management access into the App/Data VPC's App subnet using VPC interface endpoints (SSM, SSM Messages, EC2 Messages, now relocated to the dedicated Endpoints subnet in this revision) rather than creating a dedicated human-operator management subnet or deploying a bastion host.

**Alternatives considered:**
- Dedicated management subnet with a bastion EC2 instance — requires patching/operating an always-on EC2 instance purely to proxy SSH, which SSM eliminates entirely.
- Dedicated human-operator management subnet without a bastion — adds subnet-level isolation at the cost of extra CIDR carving for marginal benefit at this scale, given SG-level isolation already separates ops traffic from application traffic.

**Consequences:** Zero inbound management ports anywhere in either VPC; all human-operator access is IAM-governed and audited via CloudTrail. Headroom (`10.40.96.0/20`+) remains reserved to carve a dedicated human-operator management subnet later if a compliance requirement demands network-level isolation — this ADR's decision is unchanged by the second VPC's introduction.

### ADR-5 (new): Transit-Gateway-connected Management/Shared-Services VPC for CI/CD-to-database access

**Status:** Proposed

**Context:** The brief requires either a justified Transit Gateway or an explicit, reasoned deferral — not a silent omission. This design's CI/CD pipeline needs to run database migrations against RDS before/after each app-tier deploy. Running the migration task inside the App/Data VPC's own App subnet (as a sibling to the user-facing Fargate service) would work but shares that subnet's security-group boundary and blast radius with user-facing compute for a task that has no business being reachable the same way. The reference diagram's Central Account/CEG Account split, connected by TGW, is the pattern being mirrored here — scaled down to two VPCs in one account rather than two accounts.

**Decision:** Create a second VPC (`vpc-tda-mgmt-prod`, `10.41.0.0/16`) hosting only CI/CD-triggered tooling (an on-demand migration-runner ECS Fargate task, optional security tooling), connected to the App/Data VPC by a single AWS Transit Gateway with two VPC attachments. TGW route tables are CIDR-scoped (not any-to-any): the Mgmt VPC can reach only the App/Data VPC's Data subnets, and only the Mgmt VPC's tooling subnets are reachable from the App/Data VPC's Data subnets — no other subnet pair crosses the TGW.

**Alternatives considered:**
- VPC peering instead of TGW — works for exactly two VPCs at lower cost (no TGW attachment/data-processing fees), but doesn't scale to a third VPC (e.g., a future staging environment) without either a second peering connection or a later migration to TGW; since a second environment is a named v2+ direction, TGW is chosen now to avoid that migration later.
- No second VPC at all (migration runner inside the App/Data VPC) — rejected: shares blast radius/SG boundary with user-facing compute for a workload that should be more tightly scoped (least privilege), and doesn't establish the attachment point a future staging VPC would need.

**Consequences:** Adds ~$75-90/month in TGW costs plus the Mgmt VPC's own endpoint/NAT costs (~$100-165/month total for the VPC), and one more managed network component to monitor (TGW route table changes are a sensitive, auditable operation). In exchange: the migration runner's network reachability is provably limited to the Data subnet CIDR only (enforced at the routing layer, not just SG), and a future second environment VPC can attach to the same TGW without any change to the App/Data VPC's networking.

### ADR-6 (new): AWS Network Firewall scoped to stateful egress domain allow-listing

**Status:** Proposed

**Context:** The app tier makes outbound HTTPS calls to exactly two external SaaS APIs (OpenRouter/Cerebras for LLM inference, Massive/Polygon.io for market data). The first draft's security-group-only egress model (`allow 443 to 0.0.0.0/0`) permits a compromised or misconfigured task to make outbound HTTPS calls to *any* destination — security groups can filter by IP/port, not by TLS SNI or domain, so they cannot express "only these two API providers."

**Decision:** Deploy AWS Network Firewall, dual-AZ, with a stateful rule group allow-listing HTTPS egress by TLS SNI to the OpenRouter and Massive/Polygon.io domains only, denying all other outbound HTTPS/HTTP from the App subnets. Scoped to egress only — inbound/ingress traffic is not routed through the firewall, since CloudFront + WAF + ALB security groups already cover that path and routing ingress through Network Firewall as well would duplicate inspection without a distinct benefit at this NFR baseline.

**Alternatives considered:**
- No egress firewall (SG-only, first draft) — rejected now that the brief explicitly asks for Network Firewall to be justified or included; the SSRF/exfiltration containment gap is real even if narrow.
- Single-AZ Network Firewall — roughly halves the cost (~$290-330/month vs ~$580-650/month) at the cost of losing egress inspection (not application availability — the app tier in that AZ still runs, only chat/quote calls from that AZ fail closed or route cross-AZ) if that AZ's firewall endpoint is unavailable; offered as an explicit cost-reduction lever in §6, not silently rejected.
- Firewall also inspecting inbound/ingress traffic — rejected as duplicate coverage of what WAF already does, at added cost and latency, with no incremental threat model justification found in the PRD.

**Consequences:** Adds the single largest cost line item in this revision (~$580-650/month, dual-AZ) — explicitly flagged in §0 and Gap Q9 as a budget conversation for the user. In exchange, gains a genuine domain-level egress control that no other layer in this design provides, and AWS's NAT-Gateway-charge waiver when co-located with the firewall endpoint partially offsets the net cost increase.

### ADR-7 (new): AWS Firewall Manager not deployed

**Status:** Proposed

**Context:** The reference diagram shows AWS Firewall Manager/centrally-managed WAF/Network-Firewall/security-group policy across a multi-account estate. Firewall Manager's value proposition is centrally defining a policy once and having AWS Organizations propagate and enforce it across every member account — it is explicitly an AWS Organizations-scoped service.

**Decision:** Do not deploy AWS Firewall Manager. Manage the one WAF Web ACL and the one Network Firewall policy directly as IaC-versioned resources in the single AWS account.

**Alternatives considered:**
- Deploy Firewall Manager anyway, "for future-proofing" — rejected: Firewall Manager requires AWS Organizations and a delegated administrator account even to configure for a single member account, meaning adopting it now would require creating the multi-account structure this design otherwise deliberately avoids (A4), purely to host a policy-propagation tool with nothing yet to propagate to.

**Consequences:** No added service, no added cost, no added operational surface. Revisit this decision the moment a second AWS account is created (e.g., a staging account, or a customer-dedicated account under a future multi-tenancy model) — at that point Firewall Manager becomes the mechanism that keeps WAF/Network-Firewall/SG baselines consistent across accounts instead of copy-pasted Terraform modules.

### ADR-8 (new): Amazon API Gateway not added as the application's ingress

**Status:** Proposed

**Context:** The reference diagram fronts internal/service traffic with a Private API Gateway plus a VPC Link to an NLB, separate from the public ALB-fronted ingress. This application serves two kinds of traffic from the same FastAPI origin: REST (`/api/*`, short request/response) and SSE (`/api/stream/prices`, a connection that stays open for the lifetime of the user's session, pushing price ticks at a ~500ms cadence). AWS API Gateway (REST or HTTP API type) enforces a maximum integration timeout — a fixed, non-configurable ceiling documented at 29 seconds (`AWS API Gateway quotas documentation, retrieved 2026-10-16`) — far shorter than an SSE session's intended lifetime (minutes to hours). Additionally, no PRD requirement or idea.md persona names a third-party/partner API-client surface that would justify a *second*, separate ingress path.

**Decision:** Do not add Amazon API Gateway in front of either the REST or the SSE traffic. The ALB (behind CloudFront + WAF) remains the sole ingress for both, since ALB's idle timeout is independently configurable up to a much longer ceiling and has no fixed integration-timeout concept analogous to API Gateway's.

**Alternatives considered:**
- API Gateway in front of all traffic (replacing the ALB) — rejected outright: would force SSE clients to reconnect at least every 29 seconds, multiplying connection-setup overhead across up to 2,000 concurrent users and working against the exact "long-lived push" design idea.md §6 calls for.
- API Gateway in front of REST only, ALB in front of SSE only (split ingress) — technically avoids the timeout problem, but adds a second, more complex routing surface (two public domains or path-based routing at the CDN layer) for zero named benefit, since nothing in the PRD distinguishes REST-API consumers from SSE consumers as separate audiences.
- Private API Gateway + VPC Link to an internal NLB for a future partner/API-client surface — not built now (no named requirement), but recorded as the scaling path: if approved, use REGIONAL endpoint type (not PRIVATE, since partners are external to the VPC; not EDGE, since CloudFront already provides the CDN layer), with a VPC Link to a new internal NLB fronting a dedicated `/partner/*`-scoped target group on the existing Fargate service — explicitly excluding `/api/stream/*`, which would stay on the ALB regardless.

**Consequences:** No added service, no added cost for this revision, and no risk of silently breaking SSE behind an incompatible component. The gap this leaves (no managed API-key/usage-plan layer, no request-schema validation at the edge) is accepted at this NFR baseline — WAF's rule groups and the app's own `{"error": "..."}` validation path (constitution Principle II) are the controls doing that job today.

---

## 8. Gaps

- **Q1** [PM] Actual target concurrent-user count/growth curve — impact: ±30-50% on Fargate/RDS sizing and cost. Assumed: A1.
- **Q2** [USER] Auth provider/model (Cognito vs app-level JWT vs third-party IdP) — impact: adds a Cognito User Pool + ALB OIDC listener action if chosen; current design is provider-agnostic. Assumed: A5.
- **Q3** [USER] Committed monthly budget ceiling — impact: first cuts, in order of cost impact, would be Network Firewall (dual-AZ → single-AZ saves ~$290-325/mo, or omit entirely saves ~$580-650/mo — see §6), ElastiCache (-$50-100/mo), single NAT Gateway (-$32+/mo, against HA), or smaller/non-Multi-AZ RDS (against A2). Assumed: A2 (production-grade HA in scope) and dual-AZ Network Firewall (A9).
- **Q4** [USER] Region: `ap-southeast-1` vs `us-east-1` (lower latency to US-hosted OpenRouter/Massive) vs user-base-driven choice — impact: materially changes F6c latency. Assumed: A3.
- **Q5** [PM] Is region-loss DR in scope for v2? — impact: +70-150% cost if yes (active-passive/active-active). Assumed: A4 (single-region).
- **Q6** [PM] Does hosted v2 need a numeric LLM latency SLO (carried-over `TODO(NFR-3-SLO)`)? — impact: could reopen the v1 constitution's accepted LLM stack decision (ADR-008). Assumed: A7 (no SLO invented).
- **Q7** [PM] Combined frontend+backend ECS service (as designed) vs split into two independently scaled services — impact: +1 ECS service, +1 target group, modest cost increase if split. Assumed: combined.
- **Q8** [USER] Re-encrypt ALB-to-task traffic (F3) end-to-end, or accept plaintext inside the VPC trust boundary (as designed)? — impact: minor added cert-rotation complexity, negligible cost; posture decision. Assumed: plaintext inside VPC.
- **Q9** [USER] Network Firewall dual-AZ vs single-AZ vs omitted — impact: this is now the single largest cost lever in the design, a swing of ~$580-650/month between "omitted" and "dual-AZ" (see §6 trade-off matrix row). Assumed: dual-AZ (A9, consistent with A2's production-HA stance), but this is the gap most worth resolving explicitly before committing budget.
- **Q10** [PM] Exact list of domains to allow-list in the Network Firewall policy (OpenRouter's and Massive/Polygon.io's actual API hostnames, including any CDN-fronted or regional variants) — impact: an incomplete allow-list breaks legitimate traffic (support-ticket risk), an overly broad one defeats the control's purpose; needs the actual integration code's hostnames, not just the vendor's marketing domain. Assumed: `openrouter.ai` and the Massive/Polygon.io API domain as placeholders in §2.4 — not verified against the real integration code.
- **Q11** [PM] Is a second (e.g., staging) environment actually planned for v2, or is CI/CD-to-database access via TGW the *only* reason the Management VPC exists? — impact: if no second environment is realistically planned, the TGW/second-VPC ROI argument in ADR-5 weakens to "just for CI/CD migration access," which could alternatively be achieved more cheaply by running the migration task inside the App/Data VPC's own App subnet with a tightly scoped SG (saving the full ~$175-240/mo TGW+Mgmt-VPC cost) — flagged as a decision point, not silently resolved either way. Assumed: A8 (a second environment is plausible enough, and the reference-diagram-faithful segmentation was explicitly requested, to justify building TGW now).

None of these gaps block the design as drawn — each carries a stated assumption keeping the design complete and buildable; resolving them refines sizing, provider choice, region, and (new in this revision) the two highest-cost-impact decisions: Network Firewall AZ count (Q9) and whether the Transit Gateway/second VPC is justified by a real second-environment plan or only by CI/CD-to-database access (Q11).
