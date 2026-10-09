# Jira export: default
Generated 2026-10-09 from the PRD, Sprint file and specs. Site https://techie-journey.atlassian.net/, project DP, board 35. Jira configured: no. Confluence configured: no.

Scope requested (this run): docs, speclinks, comments. Both `docs` (Confluence) and `speclinks`/Jira issue links require a configured target — both remain disabled, so neither produces output this run. `comments` content lives in `planning/scratchpad/jira-comments.md` (append-only decision log, not duplicated here) — now includes the Sprint 1/Sprint 4 spec-approval decisions (US-3-1 narrowed, US-4-2 added) alongside the earlier sprint-planning decisions.

Spec approval status (for when speclinks/docs become available): Sprint 1 — `planning/specs/sprint-1.md`, approved (product-auditor PASS, round 2, 2026-10-09). Sprint 2 — `planning/specs/sprint-2.md`, approved (product-auditor PASS, round 2, 2026-10-09). Sprint 4 — `planning/specs/sprint-4.md`, approved (product-auditor PASS, final round 5 total — 3 original + 2 for a cross-spec factory-wiring addition surfaced during Sprint 2's audit, 2026-10-09). Sprints 3, 5-10 — no spec written yet.

Note: Sprint 4's sprint-level dependency was corrected during this run from "Sprint 1 (parallel to Sprint 2)" to "Sprint 2" — a real build-order hazard found during spec audit (Sprint 4's factory-wiring work needs a `cache` parameter Sprint 2 adds to a shared function). Critical path unaffected (still 1→2→3→5→6→8→9→10, 8 sprints) since Sprint 4 was never on it.

Levels in `jira.levels`: epics, stories, sprints, subtasks, comments. Included below from the prior full run (stories, sprints) — unchanged since last generation.

## Stories

### US-1 | Live Watchlist Price Updates | Epic EP-1 | Sprint 2 | Priority High | Labels: sprintkit, US-1, FR-2, FR-2.1, FR-2.2, FR-2.3
Description: As Alex Rivera, I want watchlist prices to update live every ~500ms so the app feels like a real trading terminal.
Acceptance criteria: Simulator generates per-ticker GBM; sector-grouped correlation (tech/finance/auto/media); 2-5% event jumps; ~500ms cadence; no non-positive prices.
Jira: not created

### US-2 | Simulator Runs Out of the Box | Epic EP-1 | Sprint 2 | Priority High | Labels: sprintkit, US-2, FR-1, FR-31
Description: As Alex Rivera, I want the app to run with realistic simulated data out of the box, no API key required.
Acceptance criteria: MASSIVE_API_KEY unset/empty selects simulator; seed prices for all ten tickers with no manual step.
Jira: not created

### US-5 | SSE Price Stream Backend | Epic EP-1 | Sprint 2 | Priority High | Labels: sprintkit, US-5, FR-4, FR-5b
Description: As Alex Rivera, I want a continuously-updating backend stream of live prices.
Acceptance criteria: SSE endpoint pushes 5-field payload per ticker; one shared cache for all clients; ~500ms cadence; long-lived connection.
Jira: not created

### US-3 | Optional Massive API Key for Real Quotes | Epic EP-1 | Sprint 4 | Priority High | Labels: sprintkit, US-3, FR-1, FR-3, FR-5b
Description: As Jordan Lee, I want to optionally supply a Massive API key so the assistant and I are working against real market quotes.
Acceptance criteria: Non-empty key selects Massive mode; tier-governed polling; rate-limited call skips cycle and retries next poll.
Jira: not created

### US-4 | Add Any Ticker to Watchlist | Epic EP-1 | Sprint 4 | Priority High | Labels: sprintkit, US-4, FR-5
Description: As Alex Rivera, I want to add any ticker symbol to my watchlist, including ones not in the default ten.
Acceptance criteria: Simulator accepts any string; Massive resolves via lookup, 400 if unresolvable; duplicate add is idempotent 200, Massive validation skipped.
Jira: not created

### US-26 | Remove Watchlist Ticker | Epic EP-1 | Sprint 4 | Priority High | Labels: sprintkit, US-26, FR-34, FR-11
Description: As Alex Rivera, I want to remove a ticker from my watchlist without affecting an open position in it.
Acceptance criteria: DELETE on unknown ticker returns 404; position/streaming/totals unaffected by removal.
Jira: not created

### US-6 | Buy/Sell Market Orders | Epic EP-2 | Sprint 3 | Priority High | Labels: sprintkit, US-6, FR-6
Description: As Alex Rivera, I want to buy or sell shares instantly at the current market price.
Acceptance criteria: Instant fill at cached price, no fees/confirmation; exact-cash buy succeeds; fractional shares accepted.
Jira: not created

### US-7 | Average Cost Recalculation | Epic EP-2 | Sprint 3 | Priority High | Labels: sprintkit, US-7, FR-8, FR-9
Description: As Alex Rivera, I want my average cost basis to update correctly on each buy.
Acceptance criteria: Weighted-average avg_cost on buy; unchanged on sell.
Jira: not created

### US-8 | No Short Selling / No Overspend (Shared Validation Path) | Epic EP-2 | Sprint 3 | Priority High | Labels: sprintkit, US-8, FR-7, FR-14, FR-35
Description: As Alex Rivera, I want to be blocked from selling more than I own or buying with insufficient cash.
Acceptance criteria: Over-sell/overspend returns 400; position deleted at qty=0; validation built as one reusable function per Constitution Principle II; atomic DB transaction per trade.
Jira: not created

### US-9 | Portfolio Snapshots | Epic EP-2 | Sprint 3 | Priority High | Labels: sprintkit, US-9, FR-13
Description: As Alex Rivera, I want my total portfolio value recorded over time.
Acceptance criteria: GET /api/portfolio/history returns snapshots; 30s cadence + post-trade snapshot; no pruning.
Jira: not created

### US-10 | Trade Commit Atomicity (Narrowed Scope) | Epic EP-2 | Sprint 3 | Priority High | Labels: sprintkit, US-10, NFR-4
Description: As Alex Rivera, I want my trades to commit reliably so I never see a half-applied trade.
Acceptance criteria: Each trade commits as one atomic transaction; full container-restart durability explicitly deferred to Sprint 10 (US-33) per 2026-10-09 user decision.
Jira: not created

### US-11 | Watchlist Panel with Flash/Sparkline | Epic EP-3 | Sprint 5 | Priority High | Labels: sprintkit, US-11, FR-15
Description: As Alex Rivera, I want a watchlist panel with flashing prices and sparklines.
Acceptance criteria: Symbol/price/change%/sparkline per ticker; flash fades ~500ms; sparkline resets on reload; tablet-functional.
Jira: not created

### US-16 | Header: Total Value, Cash, Connection Dot | Epic EP-3 | Sprint 5 | Priority High | Labels: sprintkit, US-16, FR-21, FR-12
Description: As Alex Rivera, I want a header showing live total portfolio value, cash balance, and connection status.
Acceptance criteria: Value/cash from GET /api/portfolio; connection dot green/yellow/red reflecting SSE state.
Jira: not created

### US-12 | Click Ticker to View Main Chart | Epic EP-3 | Sprint 6 | Priority High | Labels: sprintkit, US-12, FR-16
Description: As Alex Rivera, I want to click a ticker to see a larger chart.
Acceptance criteria: Click selects ticker as chart subject; replaces prior selection; canvas-based charting library.
Jira: not created

### US-13 | Portfolio Heatmap | Epic EP-3 | Sprint 6 | Priority High | Labels: sprintkit, US-13, FR-17
Description: As Alex Rivera, I want a portfolio heatmap sized by position weight and colored by P&L.
Acceptance criteria: Rectangle area proportional to weight; green/red by P&L sign; empty state when no positions.
Jira: not created

### US-14 | Positions Table | Epic EP-3 | Sprint 6 | Priority High | Labels: sprintkit, US-14, FR-19, FR-12
Description: As Alex Rivera, I want a positions table so I can review my holdings precisely.
Acceptance criteria: 6 required columns; unrealized P&L matches backend calculation exactly; full sell removes the row.
Jira: not created

### US-15 | Trade Bar (Shared Validation Path, Manual Side) | Epic EP-3 | Sprint 6 | Priority High | Labels: sprintkit, US-15, FR-20, FR-6, FR-14
Description: As Alex Rivera, I want a simple trade bar so I can execute a trade in one step with no confirmation dialog.
Acceptance criteria: Ticker+qty, buy/sell buttons, instant order; failed trade surfaces backend error verbatim; must call Sprint 3's shared validation function per Constitution Principle II.
Jira: not created

### US-16b | Persistent Simulated-Money Disclaimer | Epic EP-3 | Sprint 6 | Priority High | Labels: sprintkit, US-16b, FR-21b, NFR-15
Description: As a user, I want a persistent but unobtrusive disclaimer that this is simulated money and not financial advice.
Acceptance criteria: Visible on every load, not dismissible; persists across all interaction; unobtrusive placement.
Jira: not created

### US-16c | P&L History Chart | Epic EP-3 | Sprint 6 | Priority High | Labels: sprintkit, US-16c, FR-18
Description: As Alex Rivera, I want a line chart showing total portfolio value over time.
Acceptance criteria: Plots portfolio_snapshots.total_value from GET /api/portfolio/history; renders against unbounded snapshot series.
Jira: not created

### S7-1 | LLM Call with Structured Output Schema | Epic EP-4 | Sprint 7 | Priority High | Labels: sprintkit, S7-1, FR-22, FR-23, FR-27
Description: As Jordan Lee, I want the backend to call the LLM with my portfolio context and get back a structured response.
Acceptance criteria: Loads context + last 10 messages; LiteLLM/OpenRouter/Cerebras structured output call; no token streaming.
Jira: not created

### S7-2 | Action Execution Reusing Shared Validation Paths | Epic EP-4 | Sprint 7 | Priority High | Labels: sprintkit, S7-2, FR-24, FR-7, FR-5, FR-34, FR-35
Description: As Jordan Lee, I want every AI-proposed trade or watchlist change checked by the exact same rules as a manual submission.
Acceptance criteria: Ordered, independent per-action execution; trade actions reuse Sprint 3's validation; watchlist actions reuse Sprint 4's validation (corrected dependency).
Jira: not created

### S7-3 | Chat Response Envelope and Persistence | Epic EP-4 | Sprint 7 | Priority High | Labels: sprintkit, S7-3, FR-25, FR-26, FR-28
Description: As Jordan Lee, I want the chat response to clearly separate what the AI said from what actually happened.
Acceptance criteria: Envelope shape with backend-authored errors; persisted to chat_messages; GET /api/chat history; persist-before-respond.
Jira: not created

### S7-4 | LLM_MOCK Deterministic Test Mode | Epic EP-4 | Sprint 7 | Priority High | Labels: sprintkit, S7-4, FR-29
Description: As a developer/tester, I want a deterministic mock LLM mode.
Acceptance criteria: Mock substitutes only the LLM call; mocked overdraw still validated normally; covers every schema branch.
Jira: not created

### S7-5 | Malformed/Schema-Invalid LLM Output Handling | Epic EP-4 | Sprint 7 | Priority High | Labels: sprintkit, S7-5, FR-29b
Description: As Jordan Lee, I want the system to fail safely when the AI's response doesn't parse.
Acceptance criteria: Zero actions on parse failure; generic error message; no auto-retry; turn still persisted.
Jira: not created

### US-17 | AI Portfolio Analysis via Chat | Epic EP-4 | Sprint 8 | Priority High | Labels: sprintkit, US-17, FR-22, FR-27, FR-28
Description: As Jordan Lee, I want to ask the AI about my portfolio so I get insight without digging through tables myself.
Acceptance criteria: Submits to POST /api/chat with loading indicator; renders message verbatim; history repopulates on load.
Jira: not created

### US-18 | AI Executes Trades on Request | Epic EP-4 | Sprint 8 | Priority High | Labels: sprintkit, US-18, FR-25, FR-6, FR-24
Description: As Jordan Lee, I want the AI to execute trades with no confirmation dialog.
Acceptance criteria: trades_executed renders inline, no dialog; message renders verbatim even with errors present; multiple actions render independently.
Jira: not created

### US-19 | AI Adds/Removes Watchlist Tickers | Epic EP-4 | Sprint 8 | Priority High | Labels: sprintkit, US-19, FR-24, FR-5, FR-34
Description: As Alex Rivera, I want the AI to manage my watchlist through natural language.
Acceptance criteria: watchlist_changes_applied renders inline; idempotent duplicate-add renders as success; not-found remove renders as failure.
Jira: not created

### US-20 | Inline Confirmations and Failure Notices | Epic EP-4 | Sprint 8 | Priority High | Labels: sprintkit, US-20, FR-25, FR-27
Description: As Jordan Lee, I want inline confirmations/failures visually distinct from the AI's conversational text.
Acceptance criteria: Structured confirmation/failure rendering distinct from message; message always renders in full; loading indicator only, no invented timeout.
Jira: not created

### US-22 | One-Command Start Script | Epic EP-5 | Sprint 9 | Priority High | Labels: sprintkit, US-22, FR-30
Description: As Alex Rivera, I want to run one start script so I don't need Docker expertise.
Acceptance criteria: Multi-stage build replaces Sprint 1 skeleton; fresh-run builds+starts+prints URL; idempotent re-run; --build forces rebuild.
Jira: not created

### US-23 | Database Bind Mount Verification | Epic EP-5 | Sprint 9 | Priority High | Labels: sprintkit, US-23, FR-30, FR-31
Description: As Alex Rivera, I want my database file in a visible local folder so I can inspect, back up, or delete it myself.
Acceptance criteria: Bind mount not named volume; lazy init regression check; durable across stop/restart; host-inspectable file.
Jira: not created

### US-24 | Health-Check Endpoint | Epic EP-5 | Sprint 9 | Priority High | Labels: sprintkit, US-24, FR-33
Description: As a deployment platform, I need a health-check endpoint to confirm the app is alive.
Acceptance criteria: GET /api/health success while serving traffic; works in the real packaged image; no auth required.
Jira: not created

### US-25 | Cross-Platform Start/Stop Scripts | Epic EP-5 | Sprint 9 | Priority High | Labels: sprintkit, US-25, FR-32
Description: As Jordan Lee, I want working start/stop scripts on macOS/Linux and Windows.
Acceptance criteria: Stop never removes db/; Windows parity with macOS/Linux; both idempotent.
Jira: not created

### US-30 | Backend Pytest Suite (KR3.1-KR3.3) | Quality gate | Sprint 10 | Priority High | Labels: sprintkit, US-30, KR3.1, KR3.2, KR3.3
Description: As a developer validating the build, I want the full backend pytest suite passing so KR3.1-KR3.3's validation-path guarantees are provably met.
Acceptance criteria: Market-data/portfolio/LLM/API-route coverage per idea.md §12; 100% shared-path execution; 100% schema-branch coverage; zero validation bypasses.
Jira: not created

### US-31 | Frontend Component Test Suite | Quality gate | Sprint 10 | Priority High | Labels: sprintkit, US-31, FR-15, FR-5, FR-34
Description: As a developer validating the build, I want the frontend component test suite passing.
Acceptance criteria: Price-flash, watchlist CRUD (incl. idempotent duplicate-add), portfolio calculations, chat rendering/loading state.
Jira: not created

### US-32 | Full Playwright E2E Suite (KR1.1, KR1.2) | Quality gate | Sprint 10 | Priority High | Labels: sprintkit, US-32, KR1.1, KR1.2
Description: As a developer validating the build, I want the full E2E suite passing against the packaged container.
Acceptance criteria: Fresh-start scenario 100% pass (KR1.1); 6 named core scenarios 6/6 (KR1.2); runs against Sprint 9 packaged container with LLM_MOCK=true.
Jira: not created

### US-33 | Container-Restart Durability Test (KR1.3) | Quality gate | Sprint 10 | Priority High | Labels: sprintkit, US-33, KR1.3
Description: As a developer validating the build, I want an E2E test that executes trades, restarts the container, and verifies zero data corruption/loss.
Acceptance criteria: Baseline capture, restart via real scripts, post-restart state matches baseline exactly, 0 incidents; lazy-init does not re-seed.
Jira: not created

## Sprints

### Sprint 1 | Project Skeleton & Shared Contracts | Stories: S1-1, S1-2, S1-3, S1-4, S1-5 | Blocked by: none
Jira sprint id: not created

### Sprint 2 | Market Simulator & SSE Streaming | Stories: US-1, US-2, US-5 | Blocked by: Sprint 1
Jira sprint id: not created

### Sprint 3 | Portfolio & Trading Engine | Stories: US-6, US-7, US-8, US-9, US-10 | Blocked by: Sprint 2
Jira sprint id: not created

### Sprint 4 | Massive API Client & Watchlist Management | Stories: US-3, US-4, US-26 | Blocked by: Sprint 1
Jira sprint id: not created

### Sprint 5 | Frontend Watchlist & Header UI | Stories: US-11, US-16 | Blocked by: Sprint 2, Sprint 3
Jira sprint id: not created

### Sprint 6 | Frontend Trading UI | Stories: US-12, US-13, US-14, US-15, US-16b, US-16c | Blocked by: Sprint 3, Sprint 5
Jira sprint id: not created

### Sprint 7 | AI Chat Backend | Stories: S7-1, S7-2, S7-3, S7-4, S7-5 | Blocked by: Sprint 3, Sprint 4
Jira sprint id: not created

### Sprint 8 | AI Chat Frontend | Stories: US-17, US-18, US-19, US-20 | Blocked by: Sprint 6, Sprint 7
Jira sprint id: not created

### Sprint 9 | Docker Packaging & Deploy Scripts | Stories: US-22, US-23, US-24, US-25 | Blocked by: Sprint 6, Sprint 7, Sprint 8
Jira sprint id: not created

### Sprint 10 | E2E Testing & Polish | Stories: US-30, US-31, US-32, US-33 | Blocked by: Sprint 8, Sprint 9
Jira sprint id: not created
