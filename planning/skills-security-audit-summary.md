# Skills Security Audit Summary

Date: 2026-10-06
Source: https://www.skills.sh/api/v1/skills/audit/{source}/{skill}

## Scope
This summary covers third-party skills referenced by:
- .claude/agents/shared-skills/SOURCE.md
- .claude/agents/product-auditor/SOURCE.md
- .claude/agents/product-manager/SOURCE.md
- .claude/agents/technical-product-manager/SOURCE.md
- .claude/agents/solution-architect/SOURCE.md
- .claude/agents/ux-designer/SOURCE.md

## Did Not Pass (fail)

| Skill ID | Status Mix | Provider Details |
|---|---|---|
| plugin87/ux-ui-agent-skills/a11y-audit | fail, pass | Gen Agent Trust Hub: fail; Socket: pass; Snyk: pass |

## Review Recommended (warn present)

| Skill ID | Status Mix | Provider Details |
|---|---|---|
| microsoft/skills/cloud-solution-architect | pass, warn | Gen Agent Trust Hub: pass; Socket: pass; Snyk: pass; Runlayer: warn; ZeroLeaks: pass |
| zxkane/aws-skills/aws-serverless-eda | pass, warn | Gen Agent Trust Hub: pass; Socket: pass; Snyk: pass; Runlayer: warn |
| zxkane/aws-skills/aws-cost-operations | pass, warn | Gen Agent Trust Hub: pass; Socket: pass; Snyk: pass; Runlayer: warn; ZeroLeaks: pass |

## No Audit Record Yet (not_found)

| Skill ID | API Result |
|---|---|
| github/spec-kit/speckit-analyze | not_found |
| github/spec-kit/speckit-checklist | not_found |
| github/spec-kit/speckit-constitution | not_found |
| github/spec-kit/speckit-specify | not_found |
| plugin87/ux-ui-agent-skills/data-dashboard | not_found |

## Pass Only

| Skill ID | Provider Details |
|---|---|
| product-on-purpose/pm-skills/deliver-acceptance-criteria | Gen Agent Trust Hub: pass; Socket: pass; Snyk: pass; ZeroLeaks: pass |
| product-on-purpose/pm-skills/deliver-edge-cases | Gen Agent Trust Hub: pass; Socket: pass; Snyk: pass; ZeroLeaks: pass |
| product-on-purpose/pm-skills/deliver-prd | Gen Agent Trust Hub: pass; Socket: pass; Snyk: pass; ZeroLeaks: pass |
| product-on-purpose/pm-skills/develop-adr | Gen Agent Trust Hub: pass; Socket: pass; Snyk: pass; ZeroLeaks: pass |
| product-on-purpose/pm-skills/utility-pm-critic | Gen Agent Trust Hub: pass; Socket: pass; Snyk: pass |
| borghei/Claude-Skills/gcp-cloud-architect | Gen Agent Trust Hub: pass; Socket: pass; Snyk: pass |
| plugin87/ux-ui-agent-skills/design-doctrine | Gen Agent Trust Hub: pass; Socket: pass; Snyk: pass |
| plugin87/ux-ui-agent-skills/design-component | Gen Agent Trust Hub: pass; Socket: pass; Snyk: pass |
| plugin87/ux-ui-agent-skills/design-tokens | Gen Agent Trust Hub: pass; Socket: pass; Snyk: pass |
| plugin87/ux-ui-agent-skills/apply-aesthetic | Gen Agent Trust Hub: pass; Socket: pass; Snyk: pass |
| plugin87/ux-ui-agent-skills/design-review | Gen Agent Trust Hub: pass; Socket: pass; Snyk: pass |
| plugin87/ux-ui-agent-skills/ux-writing | Gen Agent Trust Hub: pass; Socket: pass; Snyk: pass |
| plugin87/ux-ui-agent-skills/prototype | Gen Agent Trust Hub: pass; Socket: pass; Snyk: pass |

## Notes
- A not_found result from the audit endpoint means no partner audit exists yet for that skill on skills.sh.
- A skill can have mixed provider outcomes (for example, pass from most providers and warn from one provider).
