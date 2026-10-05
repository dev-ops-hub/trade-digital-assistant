# Sprintkit session: default

**Status:** active
**Updated:** 2026-10-06 00:22 +08  **By:** alex  **Branch:** feat/sprinkit-design
**Active skill:** superpowers:writing-skills (creating `sprintkit-design`)  **Step:** RED phase — two baseline agents running, no skill written yet
**Resume with:** read the two baseline results, then write `.claude/skills/sprintkit-design/SKILL.md` against the failures they show; afterwards `/sprintkit-plan track:default specs:next` or `/sprintkit-loop track:default sprint:1`

## Where things stand

PRD approved, constitution v1.0.0, 8-sprint plan written and approved, specs for Sprints 1-3 `ready` and user-approved (2026-10-04). Sprints 4-8 carry `**Spec:** not written yet` by design — spec them one at a time just before building. Every sprint is still `[NOT STARTED]`; **there is no application code in the repo yet**. Graph: S1 > S2 > S3 > {S4, S5}; S5 > {S6, S7}; S8 needs 4, 6, 7. Critical path S1-2-3-5-6-8.

## In progress

Nothing is mid-step. Three things need a decision or are worth knowing before the next stage:

- **This repo is not the repo the session file was written against.** `origin` is `github.com/dev-ops-hub/test-trade-station` (GitHub), and the history is two commits: `a0cf973 Initial commit`, `46ab9dd first push`. The GitLab remote, the branches (`feat/jira-export-and-git-host`, `feat/confluence-publish`), the commits (`3623187`, `e01faa4`, `991d3f4`, `ddc2925`, `4f2becf`) and MR !20 recorded in earlier History lines **do not exist here**. All of `planning/` arrived in `46ab9dd` as one import. Treat the git facts below as this repo's, not the old one's.
- **Consequence for Jira:** the 14 spec web links on DP-9..DP-22 are GitLab permalinks at `ddc2925`, which this remote cannot resolve. The Confluence links (added alongside) still work. Decide whether to re-point the git links at GitHub permalinks or rely on Confluence. Jira/Confluence state itself is unchanged and still described by `planning/scratchpad/jira-mapping.json`.
- **Uncommitted work on this branch:** daisyUI wired into the `ux-designer` agent — `.claude/agents/ux-designer.md` (new "Component library: daisyUI" section, four-scope resolution, generic fallback plus a `[USER]` Gap), `SOURCE.md` note, `designing-user-interfaces/SKILL.md` step 2, `references/TEMPLATE-tokens.md`. Untracked: `.claude/skills/daisyui/` (daisyUI 5.7.x) and `skills-lock.json`. Not committed; no UX design has been run with it yet.
- **There is no `sprintkit-design` skill**, and the pipeline has no design stage. Verified 2026-10-06 across all scopes: `.claude/skills/` holds the 11 `sprintkit-*` skills plus `daisyui`; `~/.claude/skills/` is empty; nothing by that name in the plugin cache. The branch name `feat/sprinkit-design` (itself misspelled) refers to the daisyUI wiring above, not to a skill. Design work is reached only through the `ux-designer` agent and its ten vendored reference skills. `sprintkit-pipeline` chains start > plan > graph > autopilot > retro; neither `sprintkit-plan` nor `sprintkit-implement` dispatches `ux-designer` or reads `planning/ux/`, and `planning/ux/` does not exist. The UI design work is therefore orphaned from the build flow and would have to be dispatched by hand.
- **Answered 2026-10-06: create the skill.** The user chose `superpowers:writing-skills` as the method, and settled scope: (1) **position** — a stage between plan and build (`start > plan > DESIGN > graph > autopilot`), so the design can cite sprint and story IDs and slice by `Touches:`; (2) **binding** — **advisory**, so `planning/ux/` is written and `sprintkit-implement` is pointed at it, but divergence fails nothing and `sprintkit-plan`/`sprintkit-review` are left alone; (3) **scope per run** — **per-sprint slices** via a `screens:` selector mirroring `specs:`, designing the system (tokens, IA, component set) once on the first run and only the named sprints' screens after.
- Noted while scoping: `agent-config/jira_confluence.json` already lists `"ux"` in `confluence.documents`, and `sprintkit-jira` step 5a already publishes `planning/ux/**` with `ux-designer` as the default creator. The plumbing for a design stage exists; only the stage was missing.
- **RED phase in progress (writing-skills Iron Law: no skill without a failing baseline first).** Two fresh-context `general-purpose` agents were dispatched on "design the UI for Sprint 2" with no skill present, to record what they do naturally. Nothing has been written to `.claude/skills/sprintkit-design/` yet. If this session is lost, re-run the baselines rather than writing the skill from assumption.
- Waiting on: the two baseline agents.

## Decisions made (not obvious from the files)

- AI trades require explicit user confirmation (user, 2026-10-04), deliberately overriding `agent-docs/idea.md` §9. Primary persona is the trading learner. Both are load-bearing in constitution Principle I.
- Full v1 over ~3 weeks rather than cutting scope to fit the original one-week budget (user chose this over two alternatives); solo builder with AI at ~3 h/day, so autopilot's extra runners buy nothing — `sprint-graph.md`'s 4 h fallback estimates are not the real budget (~7.5 h/sprint).
- Sprints 4-8 are specced one at a time via `specs:next` just before building, not all upfront — adopted after the Sprints 1-3 run proved slow.
- Specs are edited in place by `technical-product-manager` (tools `+Edit,Write`), fenced by `.claude/hooks/tpm-path-guard.sh` to `planning/specs/*.md`. **The frontmatter hook has never been exercised on a real dispatch** — confirm a write outside `planning/specs/` is refused the first time it runs.
- STANDING INSTRUCTION (user, 2026-10-04): `AUTHOR` findings graded P2/P3 are fixed by the agent in the same revise pass, unless the fix would change a product requirement (PRD FR/NFR, scope, user-visible behaviour, a PRD-level number) — those go to the user. Recorded in `sprintkit-plan` Step 12.
- Sprints 1-3 round-3 audit fixes were applied but **not re-audited** (3-round cap reached). Sprint 3 D11 (Buy/Sell disabled while a request is in flight) is user-confirmed but deliberately absent from the PRD.
- `planning/scratchpad/requirements/` was deleted after spec approval, per the user's standing instruction. The FR/NFR tables it held survive in `planning/sprint.md`. Sprints 4-8 specs will want those tables — read them from the sprint file.

## Open questions / blockers

- Whether to re-point the Jira spec links from dead GitLab permalinks to GitHub ones (see In progress).
- Whether a design stage belongs in the pipeline at all, or whether `ux-designer` stays a hand-dispatched agent (see In progress). Nothing is blocked by this: Sprints 1-3 specs do not depend on `planning/ux/`.
- Carried as stated assumptions, not blockers: PRD Q-2 (assistant's response to advice requests), Q-3 (AI watchlist changes apply without confirmation — constitution Principle I covers trades only), Q-18 (disclosing portfolio context sent to OpenRouter), plus the constitution's `TODO(...)` lines: MONEY_REPRESENTATION, CI_PLATFORM, AMENDMENT_APPROVER, COMPLIANCE_REVIEW_CADENCE.
- Open items to fold into the Sprints 4-8 specs: Sprint 4 batch/snapshot call for the free-tier rate limit (needs a spike first), whitespace API key, poll timeout; Sprint 5 mock trigger convention, `LLM_MOCK` precedence over a real key, message retention on 503; Sprint 6 chat reply contract with Sprint 5, 2% baseline, card expiry without polling; Sprint 7 trend surface, "active day", date params; Sprint 8 CI system.

## History

- 2026-10-04: `/sprintkit-start` — interview, PRD drafted, 3 `product-auditor` rounds (REVISE, REVISE, PASS), constitution v1.0.0 written; user approved both.
- 2026-10-04: `/sprintkit-jira` — epics EP-1..EP-6 created as DP-3..DP-8; decision comments posted; older comments later marked superseded in place at the user's choice.
- 2026-10-04: agent/skill changes — 7-section decision-comment template (`comment-format.md`) adopted across the PM/TPM/auditor agents; FR/NFR tables added to the user-story template with a new TPM "Story requirements" mode; scratchpad files moved under `planning/scratchpad/`.
- 2026-10-04: `/sprintkit-plan` — feasibility put to the user, 8-sprint shape confirmed, 32 stories drafted by `product-manager`, FR/NFR tables filled by `technical-product-manager` and merged into `planning/sprint.md`; plan approved.
- 2026-10-04: Jira backlog export complete — 8 sprints (board 35, ids 35-42), 32 stories DP-9..DP-40, 9 anchor "is blocked by" links, 51 decision comments.
- 2026-10-04: specs for Sprints 1-3 written, 3 `product-auditor` Spec-mode rounds, `check_spec.py` OK for all three; user approved the specs and answered Q3 (disable). `scratchpad/requirements/` deleted.
- 2026-10-04: TPM given in-place spec editing with the `tpm-path-guard.sh` hook; `sprintkit-plan` Steps 10/12 updated accordingly.
- 2026-10-04: `/sprintkit-graph` — `planning/sprint-graph.md` written; noted runners are idle for a solo builder and the 4 h fallback estimates are not the real budget.
- 2026-10-04: Confluence publish — 8 pages in space DP under "Trade Digital Assistant"; 14 Confluence spec links added to DP-9..DP-22 beside the GitLab ones.
- 2026-10-05: `sprintkit-session.sh` narrowed — the active flag is cleared each turn and also set when a session file is `active` and tracked planning files are dirty.
- 2026-10-06: confirmed no `sprintkit-design` skill exists at any scope, and that the pipeline has no design stage wired to `ux-designer`; asked the user whether to create one. Nothing changed.
- 2026-10-06: user chose to create `sprintkit-design` via `superpowers:writing-skills`; scope settled (plan-to-build stage, advisory binding, per-sprint `screens:` slices). RED phase started: two baseline agents dispatched, no skill written.
- 2026-10-06: **session file reconciled against the files on disk** (SESSION.md step 1.3: the files win). The recorded branch, commits and GitLab MR do not exist in this repo — `origin` is GitHub and the history is two commits, with all of `planning/` imported in `46ab9dd`. Earlier History lines are kept as the record of the work, not as git references. In progress rewritten; the 223-line file compressed toward the ~80-line guidance.
