# Trade Digital Assistant — Product Requirements Document

**Source brief:** `agent-docs/idea.md` is the authoritative product brief this PRD formalizes. v1 scope is the idea doc as-is — nothing cut, nothing added mid-build (confirmed by the user). Where this PRD overrides or resolves something the idea doc leaves ambiguous, the override is called out explicitly in the relevant section.

**Evidence base:** `agent-docs/product-manager/` is empty — there is no prior user research, interview data, or market sizing behind this PRD. Every persona, risk, and goal below traces either to `agent-docs/idea.md` or to the user's direct answers during this interview; anything else is marked `ASSUMPTION` or `TBD` rather than fabricated.

---

## 1. Overview

Trade Digital Assistant is a self-hosted, single-user AI trading workstation: a Bloomberg-terminal-style dark UI that streams live (simulated or real) market prices, lets a user trade a $10,000 virtual portfolio with instant market orders, and includes an LLM chat assistant that can analyze the portfolio and autonomously execute trades or watchlist changes on the user's behalf. It ships as one Docker container with no login, no signup, and no multi-user support in v1 — distribution is broad ("anyone can run it"), but each instance is single-user by design.

## 2. Problem Statement

Retail and hobbyist individuals who want to practice trading mechanics, or who want to see what an AI "agentic" assistant can actually *do* to a portfolio rather than just talk about doing it, have no low-friction way to do either today. Real brokerage paper-trading features require account creation and are tied to a real brokerage relationship; most "AI + finance" demos are descriptive (screenshots, closed betas, or chat-only) rather than something a user can click into and watch act on real (simulated) data.

**Who is affected:** Retail/aspiring traders wanting a zero-stakes practice environment, and AI-curious hobbyists wanting to evaluate agentic AI capability in a bounded, consequence-free domain. (`ASSUMPTION` — this audience is drawn from the product brief and the user's framing, not from independent user research; `agent-docs/product-manager/` has no interview or survey evidence.)

**Impact of not solving it:** These users either avoid trying trading mechanics at all (friction of real brokerage signup), or form opinions about "AI agents" from marketing claims and chat-only demos rather than firsthand, hands-on evidence of an agent executing real actions on structured data.

**Scale of impact:** `TBD` — no usage data, waitlist, or market-sizing evidence exists. Not fabricated here.

**Business context:** This is a solo-built, no-fixed-deadline product aimed at external users (confirmed: broad self-hosted distribution, not a hosted multi-tenant service for v1). There is no company OKR or revenue model to align to — `TBD`/not applicable for v1. The "why now" is primarily technical feasibility: fast/cheap structured-output LLM inference (Cerebras via OpenRouter) and a single-Docker-container deployment model make this buildable solo without the hardest parts of real trading (order books, limit orders, multi-user auth).

## 3. Goals and Success Metrics

**v1 success is functional/demo-ready completeness, not a quantitative KPI** (confirmed by the user) — no analytics/usage instrumentation is planned for v1. Objectives below are framed accordingly; targets without a real baseline are marked `placeholder`/`TBD` rather than invented.

### Objective 1 — Ship a functionally complete, demo-ready trading terminal end to end

| KR | Metric | Baseline | Target | Evidence source |
|---|---|---|---|---|
| KR1.1 | Fresh-start happy path (clone → one start script → live prices visible) succeeds with no manual intervention | 0% (not built) | 100% pass | Playwright "fresh start" E2E scenario |
| KR1.2 | Core E2E scenarios excluding fresh-start, owned by KR1.1 (§12 idea.md: watchlist CRUD, buy, sell, heatmap/P&L render, AI chat trade, SSE reconnection) passing | 0/6 | 6/6 | `test/` Playwright suite |
| KR1.3 (guardrail) | Zero portfolio-data corruption or loss across a container restart | not evidenced | 0 incidents | Manual restart test + SQLite integrity check |

### Objective 2 — Make it feel like a professional trading terminal, not a toy

| KR | Metric | Baseline | Target | Evidence source |
|---|---|---|---|---|
| KR2.1 | Visual/interaction fidelity to the Bloomberg-style aesthetic (dark theme, price-flash, connection dot, data density — idea.md §2) | not measured | Self-review checklist: 100% of §2 criteria implemented | Manual design-review checklist |
| KR2.2 | Live price updates render without visible lag during the ~500ms SSE cadence | `placeholder` — no latency NFR specified | `TBD` | Manual observation (no instrumentation planned) |

### Objective 3 — Demonstrate credible agentic AI trading capability

**Hypothesis:** Giving the AI chat assistant authority to autonomously execute trades/watchlist changes (no confirmation dialog) will produce a demo-credible experience of an AI acting on a portfolio, not just chatting about it. Validated via mocked (`LLM_MOCK=true`) and live E2E runs; no live-user test is scoped for v1.

| KR | Metric | Baseline | Target | Evidence source |
|---|---|---|---|---|
| KR3.1 | % of LLM-proposed trades/watchlist changes that execute through the identical validation path as manual endpoints | not evidenced | 100% (correctness requirement) | Backend unit tests + chat response `errors` field |
| KR3.2 | `LLM_MOCK=true` deterministic test mode covers the full structured-output schema for CI | 0% built | 100% of documented schema branches | pytest suite |
| KR3.3 (guardrail) | AI never bypasses trading-rule validation (no short selling, no overspend) even under adversarial/malformed LLM output | not evidenced | 0 bypasses | Backend validation tests |

**Note on KR quality:** KR1.1–1.2 and KR3.1–3.2 are completion/delivery checks rather than behavior-change outcomes. This is accepted, not an oversight — the user's stated v1 success criterion is itself functional completeness, not a behavior-change KPI.

## 4. User Personas

Two personas, both `Confidence: Proto` — derived from the product brief and the user's framing during this interview, not from interviews, surveys, or analytics. Treat as working hypotheses to validate once real users try the product.

### Persona 1 — The Trader, "The Risk-Free Practicer"

> The trader wants to feel what buying and selling stocks is actually like — the price ticking, the P&L swinging — without ever risking a dollar or filling out a brokerage form.

- **Role / context:** Retail/hobbyist individual curious about trading mechanics; not a professional or institutional trader. Comfortable running a provided start script but not necessarily a developer. Desktop-first, leisure-time usage.
- **Needs:** See trading mechanics (buy/sell, avg-cost, unrealized P&L) work transparently and correctly; start trading within seconds with no login/signup; experiment freely without real-money stakes; get visually obvious feedback (price flash, heatmap color) rather than parsing a spreadsheet.
- **Not valid for:** Professional/institutional traders needing real execution, limit orders, or multi-asset order types — explicitly out of scope.
- **Design implications:** No login/signup ever; no silent trade failures (every failure must be visible with a reason); immediate visual feedback over configurability; internally consistent portfolio math is non-negotiable even though simulated prices need not mirror real markets exactly.

### Persona 2 — The Trader, "The Agentic-AI Skeptic-Explorer"

> This trader has heard "AI agents can trade for you" and wants to see it actually happen in front of them — portfolio changes, not just chat text — before they trust the idea at all.

- **Role / context:** Technically curious, AI-literate hobbyist; came specifically to test whether the AI chat panel really executes trades, not primarily to practice trading. Deliberately probes edge cases (e.g., asking the AI to overspend) to see how failures are handled.
- **Needs:** See the AI execute real actions, not just describe them; have the AI's stated action and the actual portfolio/watchlist state match exactly, every time; get a clear, structured explanation when an AI-initiated action fails, distinct from the AI's conversational text.
- **Not valid for:** Users seeking real financial advice for real-money decisions — this product is explicitly simulated and must not be read as one.
- **Design implications:** Visible inline confirmations for every executed action; honest, independent partial failure (one failed action in a multi-action turn must not hide or block the others); zero tolerance for a mismatch between what the AI says it did and what it actually did.

**Open question (not blocking v1):** whether the Risk-Free Practicer and the Agentic-AI Skeptic-Explorer are genuinely distinct kinds of trader or two modes of the same user in one session — not resolved, not load-bearing for the requirements below.

## 5. Epic Stories

### EP-1 — Market Data & Streaming Engine (P0)

**Epic Summary:** Abstracted market-data layer (GBM simulator + optional Massive/Polygon REST client behind one interface) and the SSE price stream that the frontend and AI assistant both depend on.
**Objective:** Provide continuous, source-agnostic live price data to every downstream feature.
**Benefits:** "Feels alive" terminal experience with zero setup (simulator default); real-data opt-in with no other code changes; price-cache architecture is forward-compatible with future multi-user use (not built in v1).
**Covers:** FR-1 to FR-5b, FR-34; FR-35 (cross-cutting with EP-2, EP-4)

- US-1 — As a trader, I want watchlist prices to update live every ~500ms so the app feels like a real trading terminal.
- US-2 — As a trader, I want the app to run with realistic simulated data out of the box (no API key required) so I can start practicing immediately.
- US-3 — As a trader, I want to optionally supply a Massive API key so the assistant and I are working against real market quotes.
- US-4 — As a trader, I want to add any ticker symbol to my watchlist, including ones not in the default ten, so I'm not limited to a fixed list.
- US-5 — As a trader, I want a connection-status indicator (green/yellow/red) so I know if the price stream has dropped.

**Dependencies:** None upstream (foundational). **Stakeholders/Timeframe:** TBD (no fixed dates — solo build).

### EP-2 — Portfolio & Trading Engine (Backend + Database) (P0)

**Epic Summary:** SQLite-backed portfolio model (cash, positions, trades, snapshots, chat history) and the trade-execution/validation logic shared by the manual trade bar and the AI assistant.
**Objective:** Maintain a correct, persistent single-user portfolio with trustworthy trading math.
**Benefits:** Makes practice trading believable; one validation path means trust in the manual trade bar implies trust in the AI's trades.
**Covers:** FR-6 to FR-14, FR-35 (cross-cutting with EP-1, EP-4)

- US-6 — As a trader, I want to buy or sell shares instantly at the current market price (market orders, instant fill) so I can practice without friction.
- US-7 — As a trader, I want my average cost basis to update correctly on each buy so my unrealized P&L is accurate.
- US-8 — As a trader, I want to be blocked from selling more than I own or buying with insufficient cash so my simulated portfolio behaves realistically.
- US-9 — As a trader, I want my total portfolio value recorded over time so I can see a P&L chart later.
- US-10 — As a trader, I want my portfolio data to persist across container restarts so I don't lose my progress.

**Dependencies:** EP-1 (needs live prices to fill trades and value the portfolio).

### EP-3 — Trading Terminal Frontend UI (P0)

**Epic Summary:** The dense, Bloomberg-style single-page UI: watchlist with sparklines, main chart, portfolio heatmap, P&L chart, positions table, trade bar, header.
**Objective:** Give the user a visually credible, data-dense terminal to watch markets and trade manually.
**Benefits:** Primary non-conversational interaction surface; carries the "visually stunning... Bloomberg terminal" brand promise central to the product vision.
**Covers:** FR-15 to FR-21, FR-21b

- US-11 — As a trader, I want a watchlist panel with flashing prices and sparklines so I can scan the market at a glance.
- US-12 — As a trader, I want to click a ticker to see a larger chart so I can study its price action in detail.
- US-13 — As a trader, I want a portfolio heatmap sized by position weight and colored by P&L so I can see my risk concentration visually.
- US-14 — As a trader, I want a positions table (ticker, qty, avg cost, current price, unrealized P&L, % change) so I can review my holdings precisely.
- US-15 — As a trader, I want a simple trade bar (ticker, quantity, buy/sell) so I can execute a trade in one step with no confirmation dialog.
- US-16 — As a trader, I want a header showing live total portfolio value, cash balance, and connection status so I always know where I stand.
- US-16b — As a user, I want a persistent but unobtrusive disclaimer that this is simulated money and not financial advice, so I'm never confused about the stakes. *(Added per user decision during PRD interview — not in the original idea doc.)*

**Dependencies:** EP-1 (SSE price feed), EP-2 (`/api/portfolio`, `/api/portfolio/trade`, `/api/watchlist` endpoints).

### EP-4 — AI Chat Assistant & Autonomous Trade Execution (P0)

**Epic Summary:** LLM chat panel and backend integration (LiteLLM → OpenRouter → Cerebras, structured output) that lets the assistant analyze the portfolio and autonomously execute trades/watchlist changes.
**Objective:** Let the user converse with an assistant that can act on the portfolio, not just describe it.
**Benefits:** Core product differentiator; the clearest demonstration of agentic AI capability called out in Objective 3.
**Covers:** FR-22 to FR-29, FR-29b; FR-35 (cross-cutting with EP-1, EP-2)

- US-17 — As a trader, I want to ask the AI about my portfolio and get analysis of composition, risk, and P&L so I get insight without digging through tables myself.
- US-18 — As a trader, I want the AI to execute trades on my behalf when I ask or agree, with no confirmation dialog, so the interaction feels fluid and genuinely agentic.
- US-19 — As a trader, I want the AI to add or remove watchlist tickers through natural language so I don't have to use the manual controls every time.
- US-20 — As a trader, I want inline confirmations for successful actions and inline failure notices for ones that didn't go through so I can trust what the AI actually did versus merely said.
- US-21 — As a developer/tester (operational need, not an end-user persona), I want a deterministic mock LLM mode (`LLM_MOCK=true`) so CI/E2E tests run fast, free, and reproducibly without a live API key.

**Dependencies:** EP-2 (chat-triggered trades/watchlist changes run through the identical validation path as manual endpoints), EP-3 (chat panel is a UI surface within the terminal layout).

### EP-5 — Packaging, Deployment & Operations (P0)

**Epic Summary:** Multi-stage Docker image (frontend + backend), bind-mounted SQLite volume, cross-platform start/stop scripts.
**Objective:** Let any user self-host the full app with one command and no auth/ops overhead — consistent with the confirmed v1 deployment model.
**Benefits:** Broad distribution with near-zero setup friction; defers all multi-tenancy/auth/hosting complexity to v2 as already decided.
**Covers:** FR-30 to FR-33

- US-22 — As a trader, I want to run one start script so I don't need Docker expertise to launch the app.
- US-23 — As a trader, I want my database file to live in a visible local folder (bind mount, not a named volume) so I can inspect, back up, or delete it myself.
- US-24 — As a deployment platform (operational need), the app must expose a health-check endpoint so any hosting choice can tell the app is alive.
- US-25 — As a trader, I want working start/stop scripts on both macOS/Linux and Windows so I can run this on whichever machine I have.

**Dependencies:** Packages the output of EP-1 through EP-4. **Note:** `test/docker-compose.test.yml` (E2E test infra) may need to exist earlier than full EP-5 packaging to support incremental E2E testing of EP-1–EP-4 — a sequencing note for the sprint plan, not a scope change.

## 6. Functional Requirements

Grouped by epic. Each requirement has a pass/fail condition and a source citation.

### EP-1 Market Data & Streaming

- **FR-1.** The system MUST provide a market-data abstraction with two interchangeable implementations — simulator and Massive API — selected at startup by whether `MASSIVE_API_KEY` is set to a non-empty value.
  *Pass/fail:* unset/empty → simulator mode; non-empty → Massive mode; both expose the same interface downstream. *Source: idea.md §5, §6.*
- **FR-2.** In simulator mode, the system MUST generate prices via GBM with per-ticker drift/volatility, correlated moves across related tickers, and occasional 2–5% event jumps, updating the price cache at ~500ms intervals. *Source: idea.md §6.*
- **FR-3.** In Massive mode, the system MUST poll the REST API for the union of all tracked tickers (watchlist + any ticker with an open position) on a tier-governed interval (15s free / 2–15s paid), parsing into the same cache format as the simulator. *Source: idea.md §6, §7.*
- **FR-4.** `GET /api/stream/prices` MUST be a long-lived SSE endpoint pushing (ticker, price, previous price, timestamp, change direction) for every tracked ticker at ~500ms cadence via native `EventSource`. *Source: idea.md §6, §10.*
- **FR-5.** `POST /api/watchlist` MUST validate per active backend: simulator accepts any ticker string (random seed $50–300 if uncurated); Massive resolves via a lookup call, returning 400 with `{"error": ...}` if unresolvable. **If the ticker is already on the watchlist, the endpoint MUST return 200 as an idempotent no-op (no duplicate row, no error) and MUST skip the Massive lookup/validation call entirely in that case** — resolved by user decision during this PRD's interview; the idea doc's `UNIQUE(user_id, ticker)` constraint is satisfied by checking for existence before any backend validation, not by surfacing the constraint violation as an error or re-validating an already-tracked ticker. *Source: idea.md §6, §7, §8; duplicate-add behavior and validation-skip resolved 2026-10-09.*
- **FR-5b.** The system MUST maintain a single shared in-memory price cache (holding latest price, previous price, and timestamp per tracked ticker), written by the active market-data backend's background task (simulator or Massive poller) and read by the SSE stream (FR-4) to serve all connected clients — one cache regardless of how many clients are streaming.
  *Pass/fail:* a price update from the backend task is visible to every connected SSE client within one update cycle, without each client triggering its own backend fetch. *Source: idea.md §6 ("Shared Price Cache").*

### EP-2 Portfolio & Trading Engine

- **FR-6.** `POST /api/portfolio/trade` MUST execute market orders only (`{ticker, quantity, side}`), filling instantly at the ticker's current cached price, no fees, no confirmation step. *Source: idea.md §2, §8.*
- **FR-7.** The system MUST reject short selling: a sell quantity greater than `positions.quantity` returns 400 with `{"error": ...}`, identically for trade-bar and LLM-issued trades. *Source: idea.md §7, §9.*
- **FR-8.** On a buy, `avg_cost` MUST be recalculated as `(old_avg_cost * old_qty + fill_price * buy_qty) / (old_qty + buy_qty)`; a buy with no existing position sets `avg_cost` to the fill price directly. *Source: idea.md §7.*
- **FR-9.** On a sell, `avg_cost` of the remaining position MUST remain unchanged. *Source: idea.md §7.*
- **FR-10.** When a sell brings `quantity` to exactly 0, the `positions` row MUST be deleted (not zeroed); a later buy performs a fresh `INSERT`. *Source: idea.md §7.*
- **FR-11.** Watchlist membership and open positions MUST be tracked independently: removing a ticker from the watchlist MUST NOT remove or alter its position, and the backend MUST continue streaming prices for any ticker with an open position regardless of watchlist membership. *Source: idea.md §7.*
- **FR-12.** `GET /api/portfolio` MUST return current positions, cash balance, total portfolio value, and unrealized P&L per position (`(current_price - avg_cost) * quantity`). *Source: idea.md §2, §8.*
- **FR-13.** `GET /api/portfolio/history` MUST return `portfolio_snapshots`; the backend MUST write a snapshot every 30 seconds via background task and immediately after every trade, with no retention/pruning. *Source: idea.md §7.*
- **FR-14.** A validation failure on `POST /api/portfolio/trade` (insufficient cash, over-sell, unknown ticker) MUST return 400 with `{"error": "..."}` and no partial state change. *Source: idea.md §8.*

### EP-3 Trading Terminal Frontend UI

- **FR-15.** The watchlist panel MUST show per ticker: symbol, current price with a green/red flash on change (fading ~500ms), daily change %, and a client-accumulated sparkline since page load. *Source: idea.md §2, §10.*
- **FR-16.** Clicking a ticker MUST select it as the main chart's subject (at minimum, price over time), replacing the prior selection. *Source: idea.md §2, §10.*
- **FR-17.** The portfolio heatmap MUST render each open position sized by portfolio weight, colored by P&L sign (green = profit, red = loss). *Source: idea.md §2, §10.*
- **FR-18.** The P&L chart MUST plot total portfolio value over time from `GET /api/portfolio/history`. *Source: idea.md §7, §10.*
- **FR-19.** The positions table MUST show ticker, quantity, avg cost, current price, unrealized P&L, % change per row. *Source: idea.md §2, §10.*
- **FR-20.** The trade bar MUST accept ticker + quantity with separate buy/sell buttons, submitting market orders with no confirmation dialog. *Source: idea.md §2, §3, §10.*
- **FR-21.** The header MUST show live total portfolio value, cash balance, and a connection-status dot (green/yellow/red) reflecting SSE state. *Source: idea.md §2, §10.*
- **FR-21b.** The UI MUST display a persistent, unobtrusive disclaimer that all money and trades are simulated and this is not financial advice. *Source: resolved by user decision 2026-10-09 (not in original idea doc); see Risk R6.*

### EP-4 AI Chat Assistant & Autonomous Trade Execution

- **FR-22.** `POST /api/chat` MUST load portfolio context (cash, positions with P&L, watchlist with live prices, total value) and the last 10 `chat_messages` rows before calling the LLM. *Source: idea.md §9.*
- **FR-23.** The LLM call MUST use LiteLLM via OpenRouter to `openrouter/openai/gpt-oss-120b` with Cerebras inference, requesting structured output matching `{message, trades?, watchlist_changes?}`. *Source: idea.md §9.*
- **FR-24.** Each trade/watchlist change in the structured output MUST be attempted, in order, through the identical validation path as manual endpoints; each succeeds or fails independently without blocking subsequent attempts. *Source: idea.md §9.*
- **FR-25.** The chat response envelope MUST be `{message, trades_executed[], watchlist_changes_applied[], errors[]}`, where `errors` is backend-populated post-validation (not LLM-authored) and `message` is the LLM's original text, unmodified by failures. *Source: idea.md §9.*
- **FR-26.** The backend MUST persist each chat turn to `chat_messages`, with `actions` as inline JSON (successes and failures), null for user-authored messages. *Source: idea.md §7, §9.*
- **FR-27.** There MUST be no token-level streaming of the LLM response; the frontend shows a loading indicator until the complete JSON response returns. *Source: idea.md §9.*
- **FR-28.** `GET /api/chat` MUST return recent conversation history to repopulate the chat panel on load/refresh. *Source: idea.md §8.*
- **FR-29.** When `LLM_MOCK=true`, the backend MUST return deterministic mock structured-output responses through the same execution/validation path as live responses. *Source: idea.md §5, §9, §12.*
- **FR-29b.** When the LLM returns malformed or schema-invalid structured output, the backend MUST catch the parse/validation failure, execute no actions, and return a generic assistant-style error message to the chat (e.g., "Sorry, I couldn't process that — try rephrasing") rather than retrying automatically or silently dropping the turn. *Source: resolved by user decision 2026-10-09 (idea.md §12 only required "graceful handling," without specifying the behavior).*

### EP-5 Packaging/Deployment & Operations

- **FR-30.** The system MUST run as a single Docker container on port 8000, serving the Next.js static export and all `/api/*` routes from one FastAPI process, with SQLite persisted via a bind mount of `db/` to `/app/db`. *Source: idea.md §3, §11.*
- **FR-31.** On startup, if the SQLite file/tables are missing, the backend MUST lazily create the schema and seed default data (one user profile, `cash_balance=10000.0`, ten watchlist entries: AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX), with no separate migration step. *Source: idea.md §7.*
- **FR-32.** Start/stop scripts (mac/Linux + Windows) MUST be idempotent, use the bind-mount form, and `stop` MUST NOT remove `db/` data. *Source: idea.md §11.*
- **FR-33.** `GET /api/health` MUST return a success status while the app is serving traffic normally. *Source: idea.md §8.*

### Cross-cutting

- **FR-34.** `DELETE /api/watchlist/{ticker}` and `GET` lookups for a not-found ticker MUST return 404. *Source: idea.md §8.*
- **FR-35.** All API validation failures across `POST /api/portfolio/trade`, `POST /api/watchlist`, and chat-triggered actions MUST use the uniform `{"error": "..."}` body with 400, reusing identical validation/error text between the trade bar and AI responses. *Source: idea.md §8, §9.*

### Edge Cases

| # | Area | Edge case | Expected behavior |
|---|---|---|---|
| EC-1 | Trading | Sell exactly all held shares | Succeeds; position row deleted (FR-10) |
| EC-2 | Trading | Buy with exactly enough cash | Succeeds; resulting cash_balance = 0.0 |
| EC-3 | Trading | Sell qty == held qty vs. +1 over | Equal succeeds; over returns 400 |
| EC-4 | Trading | Fractional-share quantities | Accepted (`quantity` is REAL) |
| EC-5 | Trading | Buy after a prior full sell (re-INSERT) | New row, `avg_cost` = new fill price only |
| EC-6 | Watchlist | Add a ticker already on the watchlist (Massive mode) | 200, idempotent no-op; Massive lookup/validation is skipped entirely (FR-5) |
| EC-7 | Watchlist | Remove a ticker with an open position | Position/streaming/totals unaffected (FR-11) |
| EC-8 | Watchlist | Massive mode: unresolvable symbol | 400 with `{"error": ...}`, not added |
| EC-9 | Watchlist | Massive mode: rate limit hit during polling/lookup | `TBD` — not resolved in this PRD; see Open Questions |
| EC-10 | Streaming | SSE client disconnect/network drop | `EventSource` auto-retries; dot green→yellow→red→green on reconnect |
| EC-11 | Streaming | Watchlist ticker removed while position remains open | Backend keeps polling/simulating/streaming it (FR-11) |
| EC-12 | Chat/LLM | Malformed/schema-invalid LLM output | Generic chat error message, no actions executed (FR-29b) |
| EC-13 | Chat/LLM | LLM proposes a trade that fails validation | Appended to `errors[]`; `message` unmodified; no second LLM call (FR-24, FR-25) |
| EC-14 | Chat/LLM | Multiple actions in one turn, one fails mid-list | Each attempted independently in order |
| EC-15 | Chat/LLM | `LLM_MOCK=true` mocked trade would overdraw cash | Still passes through real validation, lands in `errors[]` |
| EC-16 | Persistence | Container restarts mid-session | Bind-mounted SQLite persists; lazy-init does not re-seed existing data |

## 7. Non-Functional Requirements

- **NFR-1 (Performance — streaming cadence).** SSE price updates MUST be pushed at ~500ms per tracked ticker. *Source: idea.md §6.* Traces to FR-2, FR-4.
- **NFR-2 (Performance — flash animation).** Price flash fades over ~500ms. *Source: idea.md §2, §10.* Traces to FR-15.
- **NFR-3 (Performance — LLM response time).** Chat responses MUST return quickly enough that a loading indicator (not token streaming) is acceptable UX. *Source: idea.md §9.* `TBD`: no numeric latency SLO (e.g., p95 target) is specified anywhere; this stays qualitative for v1 per the idea doc's own framing — see Open Questions if the user wants a hard number later.
- **NFR-4 (Data integrity — trade atomicity).** Each trade execution (cash debit/credit, position upsert/delete, trade-history append, snapshot write) MUST be atomic — no partially applied trade is observable. *Source: inferred from idea.md §7 schema interdependence; `ASSUMPTION`, not explicitly stated in the idea doc.*
- **NFR-5 (Persistence — durability across restarts).** SQLite state MUST durably persist across container restarts via the bind-mounted `db/` directory. *Source: idea.md §3, §11.* Traces to FR-30, EC-16.
- **NFR-6 (Data integrity — unbounded append-only growth is acceptable).** `portfolio_snapshots` and `trades` MUST NOT be pruned or expired automatically for v1. *Source: idea.md §7.* Traces to FR-13.
- **NFR-7 (Reliability — SSE auto-reconnect).** The frontend relies on native `EventSource` reconnection; the header dot reflects connection state transitions in real time. *Source: idea.md §2, §6, §12.* Traces to FR-21, EC-10.
- **NFR-8 (Reliability — independent action execution).** A failure in one action within a multi-action chat turn MUST NOT block other actions in the same turn. *Source: idea.md §9.* Traces to FR-24, EC-14.
- **NFR-9 (Deployment — single-container simplicity).** The system MUST run from a single Docker image on a single port with no external service dependencies beyond the OpenRouter and (optional) Massive API calls. *Source: idea.md §3, §11.* Traces to FR-30.
- **NFR-10 (Explicitly out of scope for v1 — authentication/authorization).** No auth, session management, or access control is in scope for v1; all tables carry a hardcoded `user_id = "default"` to leave a schema path open for future multi-tenancy. *Source: idea.md §2, §3, §7; confirmed by user: v1 is self-hosted single-user, multi-tenant is v2.*
- **NFR-11 (Explicitly out of scope for v1 — horizontal scalability).** No horizontal scaling, multiple concurrent instances, or networked database is required; SQLite in a single container is intentional. *Source: idea.md §3, §11.*
- **NFR-12 (Accessibility — no formal target for v1).** Resolved by user decision: v1 ships without a stated WCAG conformance level. This is a known, accepted gap, not an oversight — canvas-based charts (idea.md §10) carry real accessibility tradeoffs that are deferred, not solved, in v1.
- **NFR-13 (Analytics/instrumentation — explicitly not required for v1).** No product analytics, usage telemetry, or instrumentation spec is required. v1 success is defined as functional completeness (§3), not metrics-driven validation. *Source: confirmed by user.*
- **NFR-14 (Responsive layout — desktop-first, not mobile-optimized).** The frontend MUST be functional on tablet widths but is NOT required to be optimized for phone widths. *Source: idea.md §2.*
- **NFR-15 (Legal/trust — simulator disclaimer).** The UI MUST carry a persistent, unobtrusive disclaimer that all money and trades are simulated and this is not financial advice. *Source: resolved by user decision 2026-10-09; see FR-21b, Risk R6.*

## 8. Technical Considerations

The following are accepted architectural decisions already committed in `agent-docs/idea.md`, recorded here as ADRs for traceability — not open proposals being re-litigated.

| ADR | Decision | Alternative rejected | Key tradeoff accepted |
|---|---|---|---|
| ADR-001 | SSE over WebSockets for price streaming | WebSockets | One-way only; forecloses future client→server real-time push on the same channel (not currently needed) |
| ADR-002 | Static Next.js export served by FastAPI, single origin/port | Next.js server (SSR) behind a proxy | Forecloses SSR/ISR/Next.js server features; frontend is a build-time artifact baked into the image |
| ADR-003 | SQLite over PostgreSQL | PostgreSQL | Not designed for concurrent multi-writer access; a v2 multi-tenant/hosted deployment would require a DB migration — accepted debt, named explicitly as v2, not deferred silently |
| ADR-004 | Single Docker container for the whole app | Separate frontend/backend containers + compose | Frontend and backend cannot scale or restart independently; acceptable at single-user scale |
| ADR-005 | `uv` for Python dependency/project management | pip + venv/poetry | Ties dev setup to `uv` tooling; minor for a solo build |
| ADR-006 | Market orders only — no limit orders, no short selling | Limit orders, order book, short selling | No limit orders/shorting in v1 — named explicitly as v2+ direction |
| ADR-007 | One market-data interface, two implementations (simulator default, Massive optional) | Massive-only, or simulator-only | Two implementations must stay behaviorally conformant to one interface — doubles the market-data bug surface; a user switching modes sees a visibly different update rhythm by design |
| ADR-008 | LLM stack: LiteLLM → OpenRouter → Cerebras, structured outputs, no token streaming | Token-streamed response; self-hosted/local model | No partial response visible during generation; if Cerebras latency degrades, UX degrades directly with no streaming fallback. No cost ceiling is evidenced anywhere in the idea doc — flagged as an Open Question. |
| ADR-009 | Chat failure handling: backend-appended `errors`, no second LLM call | A second LLM call to acknowledge/re-describe failures | The LLM's `message` and the backend's `errors` are composed client-side, not a single coherent narrative — a known, unmitigated UX risk (see Risk R2) |

## 9. Scope and Milestones

### In Scope (v1)

Everything in `agent-docs/idea.md`, confirmed as-is: market data + SSE streaming (both backends), watchlist management, portfolio/trading engine, trading terminal frontend UI, AI chat assistant with autonomous execution, Docker packaging & deployment scripts, and the test strategy in idea.md §12. Plus two additions resolved during this PRD interview: a persistent simulator/no-advice disclaimer (FR-21b) and the duplicate-watchlist/malformed-LLM-output behaviors (FR-5, FR-29b).

### Out of Scope (v2+)

| Item | Why out |
|---|---|
| Multi-tenancy / user accounts / login & auth | v1 is explicitly single-user, no login, by design — confirmed v2 direction, not a gap to patch in v1 |
| Hosted multi-user deployment | Depends on the above; SQLite single-file design assumes single-user and would need a DB migration first |
| Limit orders / other order types | Excluded by ADR-006 and idea.md §3 |
| Short selling | Excluded by idea.md §7 Trading Rules |
| AWS App Runner / Terraform cloud deployment | idea.md §11 names this a stretch goal only, not core v1 |
| Analytics / usage-metrics instrumentation | v1 success is functional completeness, not KPIs (confirmed) |

### Milestones (sequential, no calendar dates — solo build, no fixed deadline)

| Milestone | Scope |
|---|---|
| M1 | Market data (simulator + Massive) + portfolio/trading engine functional via API (no UI) |
| M2 | Frontend terminal UI integrated against M1's API |
| M3 | AI chat assistant integrated (LLM calls, structured outputs, auto-execution, envelope rendering) |
| M4 | Dockerized (multi-stage build, start/stop scripts) and E2E-tested (Playwright, `LLM_MOCK=true`) |

Sequencing rationale: M2 needs M1's API surface to render against; M3 needs M1's portfolio/watchlist endpoints for the LLM to act on; M4 (packaging + E2E) is last because E2E tests exercise the full stack built in M1–M3. Note for sprint planning: a thin slice of E2E test infrastructure (`docker-compose.test.yml`) may need to land earlier than full M4 packaging to support incremental testing of M1–M3.

## 10. Risks and Mitigations

| # | Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| R1 | LLM returns malformed output or hallucinates a ticker/action, causing a bad auto-executed trade | Medium | High | Structured Outputs schema enforcement; every LLM-proposed action re-validated through the identical path as manual endpoints before execution (FR-24); malformed output now explicitly surfaces a generic chat error with no actions executed (FR-29b) |
| R2 | LLM `message` text and backend `errors` disagree (LLM claims success for a rejected action) | Medium | Medium | No full mitigation decided; candidate (not yet built): constrain the system prompt from asserting outcomes it cannot guarantee |
| R3 | Massive API rate limits exceeded, or a requested symbol doesn't resolve | Medium | Low–Medium (real-data mode only; simulator unaffected) | Tier-scaled polling interval; unresolvable symbol returns 400 rather than a dead ticker. Rate-limit-exceeded handling itself remains `TBD` (EC-9) |
| R4 | Dependency on third-party LLM provider (OpenRouter/Cerebras) uptime or pricing | Low–Medium | Medium (chat/auto-execution degrades; core trading/market-data unaffected) | `LLM_MOCK=true` decouples dev/test from live provider availability; no production fallback provider is named — `TBD` |
| R5 | Scope creep on a solo, no-deadline build | Medium | High (no deadline removes the natural forcing function) | v1 scope is explicitly fixed (idea doc as-is); §9's Out of Scope table is binding — any mid-build addition is a v2 decision, not a v1 addition |
| R6 | "Trading" + an AI that autonomously executes trades could be misread as real financial advice | Low (self-hosted, single-user, no real money) | Medium (reputational/trust) | Resolved during this PRD interview: a persistent UI disclaimer is now in scope (FR-21b, NFR-15) |

## 11. Open Questions

- **LLM cost ceiling (ADR-008):** no budget/cost tolerance for OpenRouter/Cerebras usage is stated anywhere. Confirm "no budget constraint for v1" explicitly, or set a ceiling.
- **R2 mitigation:** should the system prompt be constrained to avoid asserting action outcomes it cannot guarantee, or is the current mismatch risk accepted as-is for v1?
- **R4 fallback:** confirm "no fallback provider, chat is just unavailable if OpenRouter/Cerebras is down" is the intended v1 behavior, or decide a fallback.
- **EC-9 Massive rate-limit handling:** idea.md specifies poll cadence per tier but not what happens if a call is rate-limited anyway (backoff vs. skip-and-retry-next-cycle vs. surfaced error). Not yet decided.
- **NFR-3 latency SLO:** should v1 set a numeric LLM response-time target (e.g., p95 < 3s), or stay qualitative ("fast enough for a loading indicator") as the idea doc frames it?
- **Practicer vs. Explorer:** are these genuinely distinct kinds of trader, or two modes of the same user in one session? Not load-bearing for the requirements above, but worth settling before UX/persona-driven design work goes deep.
