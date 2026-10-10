# Jira export: default
Generated 2026-10-10 from the PRD, Sprint file and specs. Site https://techie-journey.atlassian.net/, project TS, board 36. Jira configured: yes. Confluence configured: yes (space `TS` resolves to "Trade Station AI Assistant", id 1867780).

Scope requested (this run): epics, docs, comments (the sprintkit-start gate). Stories, sprints and spec links belong to the sprintkit-plan gate and are not in this run.

## Epics

### EP-1 | Market Data & Streaming Engine | Priority Highest | Labels: sprintkit, EP-1, FR-1, FR-2, FR-3, FR-4, FR-5, FR-5b, FR-34, FR-35
Description: Abstracted market-data layer (GBM simulator plus optional Massive REST client behind one interface) and the SSE price stream that the frontend and AI assistant depend on. Objective: continuous, source-agnostic live prices for every downstream feature. Benefits: a "feels alive" terminal with zero setup; real data is opt-in with no other code changes.
Jira: not created

### EP-2 | Portfolio & Trading Engine (Backend + Database) | Priority Highest | Labels: sprintkit, EP-2, FR-6, FR-7, FR-8, FR-9, FR-10, FR-11, FR-12, FR-13, FR-14, FR-35
Description: SQLite-backed portfolio model (cash, positions, trades, snapshots, chat history) and the trade-execution and validation logic shared by the manual trade bar and the AI assistant. Objective: a correct, persistent single-user portfolio with trustworthy trading math. Depends on EP-1.
Jira: not created

### EP-3 | Trading Terminal Frontend UI | Priority Highest | Labels: sprintkit, EP-3, FR-15, FR-16, FR-17, FR-18, FR-19, FR-20, FR-21, FR-21b
Description: The dense, Bloomberg-style single-page UI: watchlist with sparklines, main chart, portfolio heatmap, P&L chart, positions table, trade bar, header and the simulated-money disclaimer. Objective: a visually credible, data-dense terminal to watch markets and trade manually. Depends on EP-1 and EP-2.
Jira: not created

### EP-4 | AI Chat Assistant & Autonomous Trade Execution | Priority Highest | Labels: sprintkit, EP-4, FR-22, FR-23, FR-24, FR-25, FR-26, FR-27, FR-28, FR-29, FR-29b, FR-35
Description: LLM chat panel and backend integration (LiteLLM, OpenRouter, Cerebras, structured output) that lets the assistant analyse the portfolio and execute trades and watchlist changes through the same validation path as manual trades. Depends on EP-2 and EP-3.
Jira: not created

### EP-5 | Packaging, Deployment & Operations | Priority Highest | Labels: sprintkit, EP-5, FR-30, FR-31, FR-32, FR-33
Description: Multi-stage Docker image, bind-mounted SQLite volume, cross-platform start/stop scripts, health endpoint. Objective: one-command self-hosting with no auth or ops overhead. Packages the output of EP-1 to EP-4.
Jira: not created

## Comments (key decisions only, from planning/scratchpad/jira-comments.md)
Key (user-confirmed, or scope / safety / cross-sprint interface): US-4-1, US-3-1, S4-FR-4.16-1, US-4-2, US-1-1, US-6-1, US-8-1, US-8-2, US-9-1, US-6-2, US-6-3, US-26-1, US-16c-1 (new story for orphaned FR-18, a scope change), US-16-1 (adds a cross-sprint dependency).
Not key (stay in the log as "not posted (not key)"): S7-2-1, US-10-1, S3-REV-1.
Stories do not exist in Jira in this run, so each comment would attach to its story's epic.

## Documents (Confluence space TS, parent page "Trade Digital Assistant")
prd, constitution, sprint-plan, specs (sprint-1 to sprint-4), sprint-graph. No retros, ux or adr files exist yet.

## Dry run 2026-10-10 (scope docs, speclinks, comments)
Confluence create: Spec: Sprint 6 (Frontend Trading UI), Spec: Sprint 8 (AI Chat Frontend). Confluence update: sprint plan (Touches for Sprints 6 and 8, summary table, parallelism text), sprint graph (regenerated). Skip: PRD, constitution, specs 1-5 and 7 (unchanged since last publish).
Spec links (Confluence pages): TS-24..TS-29 -> Sprint 6; TS-35..TS-38 -> Sprint 8.
Comments (all user-confirmed, key): S8-C1-D5 -> TS-35; S8-Q1-D6 -> TS-36; S6-C1-D8, S6-C2-D9, S6-C3-D10 -> TS-24; S6-Q1-D11 -> TS-27.
