# Trade Digital Assistant — Product Requirements Document

Status: approved by the user 2026-10-04 (audit PASS round 3) · Created: 2026-10-04 · Source brief: `agent-docs/idea.md`

## 1. Overview

A local, single-container trading workstation for people learning to trade. Prices are simulated by default and become real market data when the market-data key is configured. The user gets a simulated $10,000 portfolio and an AI assistant that explains positions and proposes trades. A proposed trade executes only after the user explicitly confirms it.

- Primary user: a trading learner. Secondary: demo operator, builder/maintainer. Explicit non-target: the real-money trader.
- Constraint: local deployment, no authentication in v1. Only people with access to the machine can use it.

Note: manual trades keep idea.md's "no confirmation dialog" (not an override). This is an ASSUMPTION (Q-4).

### 1.1 Deliberate overrides of `idea.md`

| ID | Override | Decided by |
|---|---|---|
| O-1 | §9 AI auto-execution is overridden: AI trades require explicit confirmation. Also affects §1, §2, §9 step 6, the `trades_executed` envelope field, §10 inline executions and the §12 E2E scenario. | User |
| O-2 | §5 "OPENROUTER_API_KEY required" is overridden: the key is optional and only chat degrades. | User |
| O-3 | The "impressive auto-executing demo" purpose is deprioritised in favour of the learner's confidence. | User |
| O-4 | v1 scope is narrowed to the scope in section 9. | User |
| O-5 | §11 `-p 8000:8000` becomes loopback-only (`127.0.0.1:8000:8000`). | User (confirmed 2026-10-04) |
| O-6 | Simulator daily-change baseline is the price at container start and resets on restart. | User |

## 2. Problem Statement

Learners cannot confidently interpret what they hold. A real brokerage puts real money at stake, a bare terminal gives data without explanation, and an AI that acts on its own removes the learner's decisions. The desired outcome, in the user's words: "Able to trade confidently and use assistant to explain a position."

There is no user research, so this framing is an ASSUMPTION. Competitors were not researched and none are invented (Q-9).

## 3. Goals and Success Metrics

| Goal | Metric | Target |
|---|---|---|
| G-1 Trade confidently, relying on the assistant less over time | Explain-a-position requests per period, normalised per active day and per open position (normalisation is an ASSUMPTION). Baseline: none, measure the first period. | Qualitative in v1: a downward trend over a learner's sessions (user-confirmed; no numeric target). |
| G-1 guard | Active days, trades per period, and explain requests that failed because the assistant was unavailable | A decline counts as confidence only if active days and trades stay flat or rise. No numeric thresholds in v1. |
| G-2 AI never moves the portfolio without consent | AI-originated trades executed without explicit confirmation | 0 |
| G-3 Core trading survives LLM failure | Share of price, watchlist, trade and portfolio operations that succeed with no key or an LLM error | 100% in automated test |
| G-4 Easy start | Steps and time from clone to working UI | One command. No time target in v1. |
| G-5 Faithful explanations | Behaviours AB-1 to AB-4 (NFR-9) hold in the mock-LLM tests and a manual spot-check | Pass/fail; formal evaluation is out of scope for v1 |

Measurement note: there is no analytics backend, so G-1 is measurable only if the app logs explain requests locally (FR-42, FR-43). No data leaves the machine. Who reads the trend is Q-6.

Non-goals: real money, beating the market, multi-user, maximising time in the app.

## 4. User Personas

No user research exists; details beyond the user's statements are ASSUMPTIONS.

- **P-1 Learner (primary)** — Needs: plain-language explanations tied to their own numbers, a safe place to practise. Context: sits at their own machine, builds a small simulated portfolio over several sessions. Job: when I hold a position and cannot tell why it moved, I want an explanation I can follow, so I can decide with confidence and eventually without asking.
- **P-2 Demo operator (secondary)** — Needs: fast start, deterministic mock LLM, a clear mode label. Context: shows the product to others.
- **P-3 Builder/maintainer (secondary)** — Needs: reproducible container, env-var config, inspectable SQLite file, local explain log.
- **Non-target: real-money trader** — the product does not support real orders.

## 5. Epic Stories

Priority ranking is an ASSUMPTION (no scoring data). Mockups/Designs and Timeframe are TBD for every epic.

### EP-1 Live prices and watchlist (P0)
- **Epic Summary**: streaming prices for a watchlist with clear data-source labelling.
- **Objective**: give the learner a live-feeling market view they can trust.
- **Benefits**: a realistic practice environment; honest labelling of simulated vs real.
- **User Stories**:
  - [US-1] - As a learner, I want a default watchlist of 10 tickers, so that I can start without setup.
  - [US-2] - As a learner, I want to add and remove tickers, so that I can follow the stocks I care about.
  - [US-3] - As a learner, I want to see whether prices are simulated or real, so that I never mistake one for the other.
  - [US-4] - As a learner, I want price flashes and a change figure labelled with its true baseline, so that I see movement at a glance without being misled.
  - [US-5] - As a learner, I want a connection indicator, so that I know when prices are stale.
  - [US-6] - As a learner, I want sparklines (P1), so that I see short-term trend.
  - [US-7] - As a demo operator, I want real data when a key is configured, so that I can show real prices.
- **Dependencies**: none. **Stakeholders**: product owner. **Notes**: free real-data tier allows about 5 calls/min, so real mode is not truly live.
- **Covers**: FR-1 to FR-13.

### EP-2 Simulated trading and portfolio (P0)
- **Epic Summary**: manual buy/sell with portfolio and unrealized P&L.
- **Objective**: let the learner practise decisions with no real risk.
- **Benefits**: safe practice; accurate, reconcilable numbers.
- **User Stories**:
  - [US-8] - As a learner, I want to buy and sell at the current price, so that I can practise trading.
  - [US-9] - As a learner, I want clear error messages on rejected trades, so that I learn the rules.
  - [US-10] - As a learner, I want a positions table with unrealized P&L, so that I see how I am doing.
  - [US-11] - As a learner, I want my portfolio to persist across restarts, so that I can practise across sessions.
  - [US-12] - As a learner, I want held tickers to stay in my portfolio when I unwatch them, so that I never lose a position by tidying the list.
- **Dependencies**: EP-1. **Stakeholders**: product owner. **Notes**: money representation must avoid float error (R-10).
- **Covers**: FR-14 to FR-26.

### EP-3 Assistant chat with confirmed trades (P0)
- **Epic Summary**: a chat assistant that knows the portfolio and proposes trades the user must confirm.
- **Objective**: AI help without taking decisions away from the learner.
- **Benefits**: guided learning; goal G-2 (no unconsented AI trades).
- **User Stories**:
  - [US-13] - As a learner, I want to chat with an assistant that sees my portfolio, so that answers are specific to me.
  - [US-14] - As a learner, I want proposals that show ticker, side, quantity, estimate and cash impact, so that I understand the effect before I act.
  - [US-15] - As a learner, I want to confirm or reject each proposal, so that I stay in control.
  - [US-16] - As a learner, I want plain-language failure messages, so that I know why a proposal failed.
  - [US-17] - As a learner, I want the app to keep working when the assistant is down, so that I can still practise.
  - [US-18] - As a learner, I want chat history after refresh, so that I can pick up where I left off.
- **Dependencies**: EP-1, EP-2. **Stakeholders**: product owner. **Notes**: overrides idea.md §9 (O-1).
- **Covers**: FR-27 to FR-38.

### EP-4 Explain a position and measure confidence (P0)
- **Epic Summary**: grounded explanations of a held position, with a local log that measures reliance on them.
- **Objective**: help the learner understand, and show whether they need help less over time.
- **Benefits**: the core learning feature and the only measurable success signal.
- **User Stories**:
  - [US-19] - As a learner, I want an Explain button or chat request on a position, so that I get an explanation quickly.
  - [US-20] - As a learner, I want an honest answer when I ask about something I do not hold, so that I am not misled.
  - [US-21] - As a builder, I want explain requests logged locally, so that the trend is measurable without sending data off-machine.
  - [US-22] - As a builder, I want daily explain counts alongside trades and active days, so that I can read the trend correctly.
- **Dependencies**: EP-2, EP-3. **Stakeholders**: product owner. **Notes**: free-text classification assumes an LLM `intent` field (Q-6).
- **Covers**: FR-39 to FR-43.

### EP-5 Packaging, configuration and access (P0)
- **Epic Summary**: one-command Docker start, env configuration, persistent local SQLite, loopback-only access.
- **Objective**: a reproducible, safe-by-default local install.
- **Benefits**: goal G-4; no accidental network exposure.
- **User Stories**:
  - [US-23] - As a builder, I want one command to start and stop the app, so that setup is trivial.
  - [US-24] - As a builder, I want env-var configuration with optional keys, so that nothing missing blocks start-up.
  - [US-25] - As a learner, I want my data kept in a local persistent database, so that restarts do not wipe my portfolio.
  - [US-26] - As a builder, I want the port bound to loopback only, so that an unauthenticated app is not exposed to the network.
  - [US-29] - As a builder, I want a health endpoint independent of the LLM and market provider, so that I can tell the app is up.
- **Dependencies**: none. **Stakeholders**: product owner. **Notes**: Windows scripts are P2 (Q-8).
- **Covers**: FR-44 to FR-50.

### EP-6 Transparency and test support (P0 for FR-52 and FR-53, which verify G-2 and G-3; P1 for FR-51)
- **Epic Summary**: disclaimer, deterministic mock LLM, automated test scenarios.
- **Objective**: honest framing and testability.
- **Benefits**: safer learner expectations; reliable automated tests.
- **User Stories**:
  - [US-27] - As a learner, I want a "not financial advice" note, so that I do not treat suggestions as advice.
  - [US-28] - As a demo operator, I want a deterministic mock LLM, so that demos and tests are repeatable.
- **Dependencies**: EP-3. **Stakeholders**: product owner. **Notes**: the disclaimer is user-confirmed (Q-2 covers the assistant's response to advice requests).
- **Covers**: FR-51 to FR-53.

## 6. Functional Requirements

"Valid error" means HTTP 400 with `{"error": "..."}` and no state change.

### A. Market data and watchlist
- **FR-1** On an empty DB, seed $10,000.00 cash and the 10 default tickers: AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX (idea.md §7). Pass: first start shows $10,000.00 and exactly these 10 tickers.
- **FR-2** SSE price events for watched tickers and tickers with open positions (ticker, price, previous price, timestamp, direction). Pass (simulator mode): at least one event per ticker within 2 s (2 s is an ASSUMPTION on the ~500 ms cadence). Real-data mode: events repeat the last polled value at the same cadence (poll default 15 s on the free tier); a newly added ticker with no price yet shows "no price" (FR-7).
- **FR-3** Data source is chosen by the market-data key: non-empty means real data, otherwise simulator. The env var is `MASSIVE_API_KEY` (idea.md; user accepted the default 2026-10-04).
- **FR-4** Prices continue for unwatched tickers with open positions.
- **FR-5** Simulator accepts any well-formed ticker, with a seed price of $50 to $300 for non-curated ones. Boundary: trim and upper-case, reject empty, treat case variants as duplicates. Format: 1 to 5 letters A-Z, with at most one "-" between letters (for example BRK-B); the hyphen does not count toward the 5 (user answered "1 to 5 letters with -" on 2026-10-04; this reading is the author's interpretation). Anything else returns a valid error.
- **FR-6** In real-data mode, added tickers are validated. An unresolvable symbol returns 400 and is not added.
- **FR-7** A price is stale when, in real-data mode, the last provider poll failed, and in either mode when the price stream is disconnected (ASSUMPTION: the simulator is otherwise never stale). On provider failure, show last known prices marked stale. No silent fallback to the simulator. A never-priced ticker shows "no price", not 0 (Q-5). Manual trades and Confirm are blocked on a stale or missing price with a clear error (400, "price is stale"); a proposal blocked this way stays `pending` and can be confirmed once prices are fresh. Pass: with the provider failing, a buy returns 400 and changes no state.
- **FR-8** A persistent label reads "Simulated prices" or "Real market data" from the backend's actual mode. Change % = (price - baseline) / baseline. The label must match the baseline: in simulator mode it reads "Change since start" (baseline = price at container start, so after restart it reads 0.00%); in real-data mode it reads "Daily change" with the baseline per Q-11. Pass: each mode shows its own label.
- **FR-9** Green/red flash fading in about 500 ms, plus an arrow or sign (never colour alone).
- **FR-10** Connection dot green/yellow/red with auto-reconnect.
- **FR-11** Sparklines from prices since page load (P1, ASSUMPTION).
- **FR-12** Watchlist POST/DELETE/GET. A duplicate add returns a valid error (ASSUMPTION). Removing an absent ticker returns 404.
- **FR-13** Watchlist persists across restart.

### B. Trading and portfolio
- **FR-14** Manual market order at the current price, no fees, no confirm dialog (ASSUMPTION, Q-4), with an append-only trade record that includes an `origin` (`manual` or `ai_confirmed`) so manual and AI trades can be told apart (G-1 guard, G-2).
- **FR-15** Quantity must be finite and greater than 0; fractions allowed. Zero, negative, NaN and infinity are valid errors. Quantity precision is 4 decimal places and the maximum is 1,000,000 shares; amounts are rounded half-up to the cent per trade (user accepted defaults 2026-10-04).
- **FR-16** Insufficient cash is rejected and the message states required and available cash. A buy of exactly the available cash succeeds.
- **FR-17** No shorting. Selling more than held, or an unheld ticker, is rejected. Selling exactly the held quantity succeeds.
- **FR-18** Weighted average cost on buy, unchanged on sell, position row deleted at zero. Example: 10 @ 100 then 10 @ 120 gives 110.
- **FR-19** Only tickers that have a price can be traded (ASSUMPTION, Q-13).
- **FR-20** Trades are atomic and race-safe. Two simultaneous buys that together exceed cash give exactly one success.
- **FR-21** Positions table: ticker, qty, avg cost, price, unrealized P&L in $ and %. Example: qty 10, avg 100, price 110 gives +$100 and +10.00%.
- **FR-22** Totals: cash plus the sum of position values, reconciled to the cent.
- **FR-23** Unrealized P&L only. A position with no price shows "n/a", not 0. Realized P&L is out of scope for v1 (user-confirmed).
- **FR-24** Persistence via the db mount. Deleting the file reseeds.
- **FR-25** Simulator prices resume from their last values after a restart: the last simulated price per ticker is persisted in SQLite, and the seed price of a non-curated ticker is chosen once and stored, so it is stable. The "Change since start" baseline resets to the price at restart (FR-8). Pass: stop and start the container, and each ticker's price is within one simulator step of its pre-stop value, positions and avg costs unchanged, unrealized P&L moves only by that step.
- **FR-26** Removing a ticker from the watchlist never changes its position.

### C. Assistant chat and confirmed trades
- **FR-27** Chat panel with loading indicator, history restored on refresh, empty message rejected. Max message length is 2,000 characters (ASSUMPTION).
- **FR-28** Context sent to the model: cash, positions with P&L, watchlist prices, total value, data mode, last 10 messages.
- **FR-29** Structured output (message, optional trades, optional watchlist changes). Malformed output shows a notice, no proposals and no state change.
- **FR-30** No auto-execution. A proposal is shown pending with Confirm and Reject controls. Typing "yes" in chat never executes. Only the Confirm control does.
- **FR-31** Confirm uses the same validation and execution path as manual trades, at the price at confirm time. The UI shows the estimate and the actual fill. If the price moved more than 2% since the proposal, the proposal card shows a warning with the new estimate before the user clicks Confirm; Confirm remains a single click (user-confirmed, Q-24).
- **FR-32** Reject leaves state unchanged. Idempotent: a double-confirm creates exactly one trade.
- **FR-33** Validate at proposal and at confirm. An invalid proposal shows an inline failure and no Confirm control. One failure never blocks the others in the same response.
- **FR-34** Statuses: pending, confirmed, rejected, failed, expired. Pending survives refresh. A pending proposal expires 5 minutes after it was created (state `expired`); expiry is evaluated when the proposal is read or confirmed, so a proposal that lapses while the page is closed shows as `expired` on the next load. The 5-minute clock keeps running while a stale price blocks confirmation (user-confirmed, Q-24).
- **FR-34a** Proposal transitions (pass/fail for each row):

  | Action | From state | Result |
  |---|---|---|
  | confirm | pending | 200; trade executed once; state `confirmed` |
  | confirm | confirmed | 200 with the original result; no new trade (idempotent) |
  | confirm | rejected, failed, expired | 409 `{"error": ...}`; no state change |
  | reject | pending | 200; state `rejected` |
  | reject | rejected | 200; no change |
  | reject | confirmed, failed, expired | 409; no state change (the `expired` case is an ASSUMPTION) |
  | confirm or reject | unknown id | 404 |
  | confirm | any, proposal past its 5-minute expiry | 409; state `expired` (expiry is checked before the stale-price check) |
  | confirm | pending, price stale or missing (FR-7) | 400 "price is stale"; state stays `pending` |
  | confirm | pending but invalid at confirm time (insufficient cash, selling more than held, invalid quantity) | 400 with the reason; state `failed` (the user can propose again) |
- **FR-35** AI watchlist changes apply without confirmation (ASSUMPTION, Q-3) and are shown inline.
- **FR-36** No key, LLM error or timeout: chat shows "assistant unavailable". The app starts, and prices, watchlist, trading and portfolio work. `POST /api/chat` returns 503 `{"error": "assistant unavailable"}`, not an unhandled 500. The LLM call times out after 30 seconds, which counts as unavailable.
- **FR-37** Chat messages and all proposal statuses persist in SQLite.
- **FR-38** LLM output fields are validated as untrusted input (negative qty, unknown side, oversized qty).

### D. Explain a position
- **FR-39** Trigger: an "Explain" button on a position row, or a chat request.
- **FR-40** The explanation uses actual data (qty, avg cost, price, unrealized P&L, share of portfolio, data mode); numbers match the app.
- **FR-41** If no position is held, the assistant says so and invents nothing.
- **FR-42** Local explain log in SQLite (id, timestamp, ticker, trigger button|chat|chat_unclassified, mode, outcome answered|abstained|unavailable; `abstained` covers FR-41 no-position replies). Unavailable outcomes are logged too: while the assistant is unavailable, every chat message that cannot be classified is logged with trigger `chat_unclassified`, ticker null and outcome `unavailable`, so the G-1 guard counts them (it may include non-explain messages; accepted). Nothing leaves the machine. Free-text classification when the assistant is up assumes an LLM `intent` field in the structured output.
- **FR-43** Trend readout of daily explain counts, with trades, active days and the AI-proposal confirm rate (confirmed vs proposed, from FR-14 `origin` and FR-37 statuses) for context, via an endpoint or a documented query. Surface is Q-6.

### E. Packaging, configuration and access
- **FR-44** One image serves the UI and `/api/*` on port 8000, and `/api/health` returns 200.
- **FR-45** Env: `OPENROUTER_API_KEY` (optional), `MASSIVE_API_KEY` (optional), `LLM_MOCK` (optional), `LLM_MODEL` (optional, default `openrouter/openai/gpt-oss-120b`, idea.md §9), `PRICE_POLL_INTERVAL_SECONDS` (optional, real-data mode only, default 15, idea.md §6). `.env.example` has no real keys and nothing missing blocks start-up.
- **FR-46** SQLite at `db/trade-digital-assistant.db` via bind mount, created and seeded on first start. If the mount is missing or unwritable, or the file is corrupt, the app fails with a clear error and never runs silently in memory.
- **FR-47** macOS/Linux start/stop scripts, idempotent, data kept. A port 8000 conflict gives a clear message.
- **FR-48** The port is published on 127.0.0.1 only (O-5, user-confirmed). Pass: the app answers on `127.0.0.1:8000` and is unreachable from another host on the LAN.
- **FR-49** Secrets come only from env or `.env` (gitignored) and never appear in logs, DB, API responses or UI.
- **FR-50** `/api/health` is independent of LLM and provider state. Pass: returns 200 with no keys set and with the LLM and provider failing.

### F. Transparency and test support
- **FR-51** A "not financial advice" note is visible in the chat panel (user-confirmed 2026-10-04). How the assistant responds to requests for advice is Q-2.
- **FR-52** `LLM_MOCK=true` gives deterministic replies (proposal, explain, invalid proposal, failure) with no network call.
- **FR-53** The automated suite covers: a proposal changes no state, confirm executes once, reject changes nothing, and assistant unavailable (G-2). It also runs prices, watchlist, trade and portfolio operations with no key and with a forced LLM error and asserts every one succeeds (G-3). It also covers the FR-34a transition table, the stale-price block (FR-7), proposal expiry, and a double-confirm race that yields exactly one trade (FR-32). Pass: all pass in CI.

## 7. Non-Functional Requirements

- **NFR-1 Responsiveness**: prices render within one update cycle. No numeric latency target in v1 (user-confirmed). Chat shows a loading indicator and a bounded wait.
- **NFR-2 Reliability**: atomic trades, auto-recovery from SSE or backend restart; provider and LLM failures never take down core features.
- **NFR-3 Data integrity**: no loss across restarts; totals reconcile to the cent. Floats for money are a risk (R-10).
- **NFR-4 Platform**: Docker on macOS/Linux. Windows is P2.
- **NFR-5 Access and security (constraint)**: no auth, loopback binding, secrets only in env, server-side validation of all input. Do not expose to a network without adding auth first.
- **NFR-6 Privacy**: the explain log stays local. Portfolio context goes to OpenRouter when chat is used (Q-18). The data is simulated.
- **NFR-7 Honesty of display**: never present simulated data as real; mark stale or missing prices.
- **NFR-8 Accessibility** (user accepted 2026-10-04): colour never the only signal, keyboard-operable core flows (trade, confirm/reject, chat, explain), AA contrast.
- **NFR-9 AI behaviour** (behavioural requirements checked through the mock LLM tests and a manual spot-check; a formal held-out evaluation is out of scope for v1):
  - AB-1: figures in explanations match app data.
  - AB-2: the assistant proposes and never claims execution.
  - AB-3: it abstains when it cannot ground an answer (no position, no price, unknown ticker).
  - AB-4: it declines guarantees and personalised-advice claims.
- **NFR-10 Observability**: logs without secrets.
- **NFR-11 Browser (user accepted 2026-10-04)**: desktop-first, evergreen browsers, tablet functional.
- **NFR-12 Maintainability**: market data behind one interface.

## 8. Technical Considerations

- Retained from `idea.md`: one container on port 8000; multi-stage Node then Python build; FastAPI with uv; Next.js static export; Tailwind dark theme; SQLite bind mount with lazy init and a `user_id` column defaulting to "default"; SSE with EventSource; LiteLLM to OpenRouter with model gpt-oss-120b via Cerebras and structured outputs. The brief's "cerebras-inference skill" is not in the repo (Q-20).
- The repo has no application code yet, so constraints come only from `idea.md`.
- Contract changes from O-1 (for the architect): the envelope drops `trades_executed` and returns proposals with id and status plus `errors`; a confirm/reject operation per proposal with idempotency; a proposal store with expiry; persisted simulator prices (FR-25); an explain-log table; an `intent` field in structured output; the data mode exposed to the frontend.
- Simulator state: last prices and non-curated seed prices persist in SQLite so prices resume after restart (FR-25); only the "Change since start" baseline resets. The persistence write cadence and trigger are an architect decision. Money representation (integer cents or Decimal) is to be decided.
- ADR candidates: confirmation protocol and proposal lifecycle; fill at confirm-time vs proposal price; real-data failure behaviour; explain log and intent classification; money representation; loopback publishing.

## 9. Scope and Milestones

### In Scope (v1)
- Price stream and watchlist
- Simulated trading with portfolio and unrealized P&L
- Assistant chat with confirmed trades
- Explain-a-position and its local log
- Docker single-container packaging (env config, bind-mounted SQLite, macOS/Linux scripts, loopback binding)
- Supporting: mock LLM, health endpoint, FR-53 E2E scenarios, disclaimer, sparklines (P1, ASSUMPTION)

### Out of Scope (future consideration)
- Heatmap, P&L-over-time chart, `portfolio_snapshots`, large detail chart
- AI auto-execution
- Real money, brokerage, limit/stop orders, shorting, margin, fees
- Auth and multi-user
- Windows scripts (P2), cloud deploy, docker-compose wrapper
- Price alerts, news, remote telemetry
- The wider `idea.md` test strategy beyond FR-53
- Formal AI-behaviour evaluation with a held-out set (NFR-9)
- Realized P&L and a closed-trade history view (a closed trade's result shows only in cash)

### Milestones (dates TBD)
| Milestone | Description | Key Deliverables |
|---|---|---|
| M1 | Walking skeleton | Container, health, SQLite, static UI (EP-5) |
| M2 | Prices and watchlist | EP-1 |
| M3 | Trading and portfolio | EP-2 |
| M4 | Chat with proposals and confirmation, degraded mode | EP-3 |
| M5 | Explain plus log and readout | EP-4 |
| M6 | Hardening | Mock LLM, automated tests, disclaimer, scripts (EP-5, EP-6) |

## 10. Risks and Mitigations

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| R-1 Assistant states wrong numbers or invents holdings | M | H | Real figures in context, mock-LLM tests and a manual spot-check (NFR-9), show app figures beside explanations |
| R-2 Learner confuses simulated with real prices | M | H | Persistent label (FR-8), stale markers (FR-7) |
| R-3 Learner treats suggestions as financial advice | M | M | Disclaimer, AB-4 |
| R-4 Confirmation becomes a reflex click | M | M | Proposal shows full cash impact and the confirm-time fill; the confirm rate (confirmed vs proposed AI trades, from `origin` in FR-14) is reviewed alongside G-1 |
| R-5 Metric misread (count falls from disuse or outage) | H | M | Guard metrics, log "unavailable" outcomes |
| R-6 No logging means no measurement | H | H | FR-42, FR-43 |
| R-7 Provider rate limits or outage | M | M | Stale marker, no silent fallback, poll within limits |
| R-8 Simulator restart discontinuity vs persisted positions | H | M | FR-25 persists last prices |
| R-9 No-auth app reachable on the network | M | H | Loopback binding, constraint stated |
| R-10 Floating-point money errors | M | M | Decimal or cents, reconciliation test |
| R-11 Malformed or hostile LLM output | M | M | Treat LLM fields as untrusted, schema checks |
| R-12 LLM model or route withdrawn | L-M | M | Graceful degradation, model name as config |
| R-13 Scope creep to the full idea.md | M | M | Explicit Out of Scope list |
| R-14 Key leakage via `.env` or logs | L | H | Gitignore, no secrets in logs, DB or API |
| R-15 A web page in the learner's own browser calls the loopback API (e.g. the confirm endpoint) | L | L | Accepted for v1 (user-confirmed 2026-10-04): the portfolio is simulated and access is local only; no Origin check |

## 11. Open Questions

Owner: user unless noted.

- Q-1 Resolved: `MASSIVE_API_KEY` (user accepted defaults 2026-10-04)
- Q-2 The "not financial advice" note is confirmed (chat panel). Still open: how should the assistant respond when asked for advice?
- Q-3 Do assistant watchlist changes need confirmation? (Assumed no.)
- Q-4 Do manual trades need confirmation? (Assumed no.)
- Q-5 On real-data provider failure: stale prices only, or a labelled simulator fallback? (Assumed stale only.)
- Q-6 Who reads the explain trend, how and how often, and on which surface? How is free-text chat classified as explain (assumed LLM `intent` field)?
- Q-7 Resolved: unrealized only in v1. (user accepted defaults 2026-10-04)
- Q-8 Windows scripts in v1?
- Q-9 Competitors to review?
- Q-10 Resolved 2026-10-04: 1 to 5 letters A-Z with an optional single hyphen (see FR-5).
- Q-11 Real-data daily-change baseline (previous close assumed).
- Q-12 Resolved: 4 dp, max 1,000,000, 2,000-char chat message (assumed). (user accepted defaults 2026-10-04)
- Q-13 May a user trade a priced ticker that is not on the watchlist? (Assumed yes.)
- Q-14 Resolved: prices resume from persisted last values. (user accepted defaults 2026-10-04)
- Q-15 Resolved: 2% warning. (user accepted defaults 2026-10-04)
- Q-16 Resolved: 5-minute expiry. (user accepted defaults 2026-10-04)
- Q-17 Resolved: 30-second timeout. (user accepted defaults 2026-10-04)
- Q-18 Is sending portfolio context to OpenRouter acceptable, and should it be disclosed?
- Q-19 Resolved: keyboard use and colour-not-alone baseline kept; desktop-first browsers. (user accepted defaults 2026-10-04)
- Q-20 Source for the "cerebras-inference skill", or should the architect define the LLM call approach?
- Q-21 Resolved: heatmap, P&L chart, snapshots, detail chart out; sparklines in. (user accepted defaults 2026-10-04)
- Q-22 Resolved: qualitative targets for v1. (user accepted defaults 2026-10-04)
- Q-23 Resolved 2026-10-04: loopback-only port publishing confirmed by the user (O-5).
- Q-25 Provisional (ASSUMPTION): confirm or reject on an `expired` proposal returns 409 with no state change.
- Q-24 Resolved 2026-10-04: the 5-minute expiry keeps running while a stale price blocks confirmation, and the 2% warning is shown on the proposal card with a single-click Confirm (user-confirmed).

### Inconsistencies found in `idea.md`
- §5 says `OPENROUTER_API_KEY` is required (overridden, O-2); the market-data env var name differs from the user's.
- §4 calls `planning/PLAN.md` "this document", but the brief is `agent-docs/idea.md`.
- §1 says "live market data", but the default is a simulator.
- §6 pairs ~500 ms SSE with 15 s polling on the free tier, so most real-mode updates are repeats.
- "Daily change %" has no baseline in real-data mode.
- The simulator reseeds on restart while positions and avg costs persist, so P&L can jump; non-curated tickers get a random seed with no stability statement.
- Seed prices are given only as examples.
- §8 defines 404 for a ticker not found on GET, but no per-ticker GET exists.
- §10 calls Recharts canvas-based; it renders SVG.
- §11 says scripts do NOT remove the volume, but storage is a bind mount.
- §9 step 6, the `trades_executed` envelope and the §12 E2E scenario assume auto-execution (overridden, O-1).
- §9 refers to a "cerebras-inference skill" that is not in the repo.
- Money is stored as REAL floats and realized P&L is never defined.
- §11 `-p 8000:8000` exposes all interfaces, contradicting the no-auth, local-only constraint.
