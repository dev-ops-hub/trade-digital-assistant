---
name: aws-cloud-architecture
description: Decision-first AWS architecture guidance for production systems across compute, storage, databases, networking, security, reliability, operations, and cost. Use when designing or reviewing AWS system architecture, service selection, and trade-offs.
version: 2.0.0
category: cloud-infrastructure
tags:
  - aws
  - cloud-architecture
  - infrastructure
  - devops
  - serverless
  - well-architected
prerequisites:
  - Basic cloud architecture knowledge
  - AWS account context (existing or planned)
  - Clear workload goals and constraints
---

# AWS Cloud Architecture

Use this skill for architecture decisions, not for copying large templates. Keep recommendations grounded in requirements and trade-offs.

## When to use

- Choosing AWS services for new systems or major redesigns
- Reviewing architecture for reliability, security, scalability, and cost
- Designing migration paths from local/on-prem to AWS
- Evaluating serverless vs containers vs EC2

## Do not use this skill for

- Writing full infrastructure templates from scratch without confirmed requirements
- Recommending services without non-functional requirements (NFRs)
- Blind "best practice" checklists without workload context

## Required input before recommending architecture

Collect these first:

1. Workload type: web app, APIs, event-driven, data pipeline, ML, internal tools
2. NFR baseline: availability target, latency SLO, RTO/RPO, throughput, compliance
3. Data profile: read/write ratios, size growth, consistency needs, retention
4. Traffic pattern: bursty vs steady, regional vs global
5. Team capability: ops maturity, IaC preference, on-call ownership
6. Cost model expectations: baseline budget, scaling envelope, hard caps

If key inputs are missing, ask targeted questions before selecting services.

## Decision workflow

### 1) Pick compute model

- Choose Lambda + API Gateway when traffic is variable, low ops overhead is preferred, and runtime/model limits are acceptable.
- Choose ECS/Fargate when you need container portability and moderate control without full cluster operations.
- Choose EKS when platform standardization, custom scheduling, or Kubernetes ecosystem requirements justify complexity.
- Choose EC2/ASG when you need maximum control, custom runtimes, or specialized host-level tuning.

### 2) Pick data layer

- DynamoDB for high-scale key-value access patterns and predictable low-latency lookups.
- Aurora/RDS for relational workloads, transactional joins, and SQL-heavy use cases.
- S3 for object storage, data lakes, artifacts, backups, and static assets.
- ElastiCache/Redis for read-through/write-through caching and hot-key protection.

### 3) Pick network edge

- CloudFront + WAF for global content delivery and edge protection.
- ALB for HTTP/HTTPS load balancing with path/host routing.
- NLB for ultra-low-latency TCP/UDP or static IP requirements.
- Route 53 for DNS routing, health checks, and failover policy.

### 4) Apply security baseline

- IAM least privilege with role-based access and short-lived credentials.
- KMS encryption at rest, TLS in transit, secret rotation with Secrets Manager.
- Private subnets for stateful/internal services, controlled egress paths.
- Organization-level guardrails where applicable (SCPs, account boundaries).

### 5) Validate reliability and recovery

- Multi-AZ for stateful services with tested failover.
- Backup/restore policy with tested restore runbooks.
- Explicit RTO/RPO validation against architecture choices.
- Health checks, autoscaling policies, and circuit-breaker behavior.

### 6) Validate cost model

- Right-size baseline resources.
- Use autoscaling and serverless where elasticity benefits are real.
- Apply lifecycle policies (S3, logs, snapshots) to cap retention cost.
- Define cost alarms and monthly guardrails before production rollout.

## Architecture output contract

When using this skill, produce outputs in this structure:

1. Proposed target architecture (one primary, one fallback)
2. Service selection rationale by layer (compute, data, network, security)
3. Trade-off matrix:
- operational complexity
- performance envelope
- reliability posture
- cost profile
4. Failure modes and mitigations
5. Cost drivers and optimization levers
6. Validation plan (load, failover, backup/restore, security checks)
7. Open risks and assumptions

## Standard reference patterns

Use these as starting points, then adapt to workload constraints:

- Serverless API: CloudFront -> API Gateway -> Lambda -> DynamoDB (+ SQS/SNS as needed)
- Containerized service: CloudFront -> ALB -> ECS/Fargate -> Aurora/Redis
- Data ingestion: Kinesis/EventBridge -> Lambda/ECS workers -> S3/Aurora -> Athena/Glue
- Internal app: Route 53 private DNS -> ALB/NLB -> ECS/EC2 -> RDS, with SSO/IAM Identity Center

## Review checklist (quick pass)

- Availability target mapped to Multi-AZ and failover design
- RTO/RPO mapped to concrete backup/restore approach
- Security controls mapped to IAM, KMS, network boundaries, and secret handling
- Observability mapped to metrics, logs, traces, and actionable alerts
- Cost controls mapped to scaling, storage lifecycle, and spend alarms

## Official references

Use version-aware AWS docs when details are required:

- Well-Architected Framework: https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html
- Architecture Center: https://aws.amazon.com/architecture/
- AWS Prescriptive Guidance: https://docs.aws.amazon.com/prescriptive-guidance/
- Security Best Practices: https://docs.aws.amazon.com/security/
- Reliability Pillar: https://docs.aws.amazon.com/wellarchitected/latest/reliability-pillar/welcome.html
- Cost Optimization Pillar: https://docs.aws.amazon.com/wellarchitected/latest/cost-optimization-pillar/welcome.html

## Escalation guidance

Escalate to deep design only when needed:

- Multi-region active-active requirements
- Strict compliance/regulatory constraints
- High-throughput/ultra-low-latency hard SLOs
- Complex migration with zero-downtime constraints

For those cases, produce an ADR-style architecture decision package instead of ad hoc recommendations.
