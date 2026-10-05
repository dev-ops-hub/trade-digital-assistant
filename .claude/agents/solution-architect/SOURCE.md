# Source

The `solution-architect` agent's skill library (`skills/`) mixes vendored third-party skills and files written for this repository. Each origin keeps its own license. The agent reads these files on demand; they are not auto-loaded as skills (they live outside `.claude/skills/`).

| Skill | Origin | Version | License | Local changes |
|---|---|---|---|---|
| cloud-solution-architect | [microsoft/skills](https://github.com/microsoft/skills), `.github/skills/cloud-solution-architect` | commit `ce7edea` (2026-10-02) | MIT | None |
| gcp-cloud-architect | [borghei/Claude-Skills](https://github.com/borghei/Claude-Skills), `engineering/gcp-cloud-architect` | commit `5318eda` (2026-09-27), skill v1.1.0 | MIT + Commons Clause | `scripts/` left out (the agent has no shell); `SKILL.md` still names them |
| aws-serverless-eda | [zxkane/aws-skills](https://github.com/zxkane/aws-skills), `plugins/serverless-eda/skills/aws-serverless-eda` | commit `68530c6` (2026-06-15) | MIT | None |
| aws-cost-operations | zxkane/aws-skills, `plugins/aws-cost-ops/skills/aws-cost-operations` | commit `68530c6` (2026-06-15) | MIT | None |
| develop-adr | Shared skill: the folder here holds only a `SKILL.md` pointer to `../shared-skills/develop-adr/`. Origin, version and license are in [`../shared-skills/SOURCE.md`](../shared-skills/SOURCE.md) | pm-skills 2.33.0 | Apache-2.0 | None |
| designing-system-architecture | Written for this repository | — | Same terms as this repository | — |

## Upstream URLs

Where each third-party skill was obtained, as a public URL pinned to the version vendored here (the tag or commit in the table above). Skills written for this repository have no upstream.

| Skill | Obtained from |
|---|---|
| cloud-solution-architect | <https://github.com/microsoft/skills/tree/ce7edea90860e0c69fa36db164584c87908e09f5/.github/skills/cloud-solution-architect> |
| gcp-cloud-architect | <https://github.com/borghei/Claude-Skills/tree/5318eda16c134c500c237425404975545c0eedd2/engineering/gcp-cloud-architect> |
| aws-serverless-eda | <https://github.com/zxkane/aws-skills/tree/68530c6f296ccd2f5e99c79782f3e0fbf962c51a/plugins/serverless-eda/skills/aws-serverless-eda> |
| aws-cost-operations | <https://github.com/zxkane/aws-skills/tree/68530c6f296ccd2f5e99c79782f3e0fbf962c51a/plugins/aws-cost-ops/skills/aws-cost-operations> |

Shared skills (`develop-adr`): URLs are in [`../shared-skills/SOURCE.md`](../shared-skills/SOURCE.md).

## Notes

- The vendored skills were written for interactive sessions with MCP servers, CLI tools and scripts. The agent definition, [`../solution-architect.md`](../solution-architect.md), tells the agent to ignore those and use the reference files; the vendored files are unedited.
- The Commons Clause on `gcp-cloud-architect` forbids selling the software; vendoring it for use in this repository is allowed.
- Not vendored from zxkane/aws-skills: `aws-cdk-development`, `aws-sst-development`, `aws-agentic-ai` and `aws-mcp-setup` (build tooling, not architecture method).
- `designing-system-architecture` was tested per superpowers:writing-skills. Baseline (persona only, no skill): the design omitted sources for cost figures, ADRs and a relayable Gaps list. With the skill: every figure carried a basis, decisions became ADRs and open questions became `Q<k>` items.

## Refreshing

Copy the same folders from a newer upstream commit, update the commit and date above, and re-check that `scripts/` is still excluded from `gcp-cloud-architect`. Edit vendored files only deliberately, and record any edit in the **Local changes** column.
