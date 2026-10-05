# Source

Skills used by more than one sprintkit agent live here, once. Each agent keeps a folder of the same name in its own `skills/` library, containing only a `SKILL.md` pointer to the copy here, so the agent's library still lists every skill it uses but the content is never duplicated.

Pointer files carry no YAML frontmatter on purpose: any Markdown file with frontmatter under `.claude/agents/` registers as an agent type.

| Skill | Origin | Version | License | Local changes | Pointed to by |
|---|---|---|---|---|---|
| deliver-acceptance-criteria | [pm-skills](https://github.com/product-on-purpose/pm-skills) (Product on Purpose), marketplace `product-on-purpose` | 2.33.0 | Apache-2.0 | None. Upstream `HISTORY.md` and `evals/` left out | technical-product-manager, product-manager |
| deliver-edge-cases | pm-skills | 2.33.0 | Apache-2.0 | None. Upstream `HISTORY.md` and `evals/` left out | technical-product-manager, product-manager, product-auditor |
| deliver-prd | pm-skills | 2.33.0 | Apache-2.0 | None. Upstream `HISTORY.md` and `evals/` left out | product-manager, product-auditor |
| develop-adr | pm-skills | 2.33.0 | Apache-2.0 | None. Upstream `HISTORY.md` and `evals/` left out | product-manager, solution-architect |

## Upstream URLs

Where each third-party skill was obtained, as a public URL pinned to the version vendored here (the tag or commit in the table above). Skills written for this repository have no upstream.

| Skill | Obtained from |
|---|---|
| deliver-acceptance-criteria | <https://github.com/product-on-purpose/pm-skills/tree/v2.33.0/skills/deliver-acceptance-criteria> |
| deliver-edge-cases | <https://github.com/product-on-purpose/pm-skills/tree/v2.33.0/skills/deliver-edge-cases> |
| deliver-prd | <https://github.com/product-on-purpose/pm-skills/tree/v2.33.0/skills/deliver-prd> |
| develop-adr | <https://github.com/product-on-purpose/pm-skills/tree/v2.33.0/skills/develop-adr> |

## Migration status

| Agent | Shared skills it uses | Status |
|---|---|---|
| technical-product-manager | deliver-acceptance-criteria, deliver-edge-cases | Pointers in place |
| product-manager | deliver-acceptance-criteria, deliver-edge-cases, deliver-prd, develop-adr | Pointers in place |
| product-auditor | deliver-edge-cases, deliver-prd | Pointers in place |
| solution-architect | develop-adr | Pointers in place |

## Refreshing

Copy the skill folder from a newer pm-skills version over the one here and update the version above. Every agent points here, so one copy updates all of them.
