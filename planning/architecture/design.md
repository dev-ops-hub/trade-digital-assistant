# Trade Digital Assistant: Architecture Design

**Status:** ready
**Revised:** 2026-10-10 (concurrency & failure handling, test architecture, accuracy fixes)
**Sources:** `agent-docs/idea.md` (authoritative brief), `planning/product-req-document(PRD).md` (§5 epics, §6 FRs, §7 NFRs, §8 ADRs, §9 scope), `planning/constitution.md` v1.0.0, `planning/sprint.md`
**Target platform:** on-prem (local single host, one Docker container — no cloud account exists)

## 0. Summary (REQUIRED)

The recommended option is the single-Docker-container, single-FastAPI-process, single-SQLite-file shape the PRD and constitution already commit to (ADR-002/003/004 inline): one uvicorn worker serving the Next.js static export, all `/api/*` routes, and the SSE stream on port 8000, with SQLite persisted via a bind mount of `db/` → `/app/db`. Infrastructure cost is **$0/month** (the user's own hardware, no cloud resources); the only variable external cost is OpenRouter → Cerebras LLM usage, which is `UNVERIFIED` because no ceiling is stated anywhere (PRD §11 Open Question) — see `ASSUMPTION A4`. The two assumptions that move the design most are **A1** (exactly one human user, one event loop, loopback-only) and **A5** (money/quantity arithmetic pinned to `decimal.Decimal` at the application layer while SQLite stores `REAL`, so FR-8's "no rounding" is honored without inventing a numeric SLO or a schema change). Because SQLite access is blocking, all DB I/O is dispatched off the event loop to a single worker thread behind ADR-012's lock-guarded single writer (ADR-013), background tasks are supervised in-process, and delivery is gated by the §3.3 test architecture (Constitution VI). The hosting/structure decision is sized against the PRD §7 NFR table in full, not against any imagined peak.

## 1. Requirements and NFR baseline (REQUIRED)

### Assumptions

| ID | Assumption | Why it matters | Basis |
|---|---|---|---|
| A1 | Exactly one human user, running one browser tab, reaching the app only via `127.0.0.1:8000`. | Bounds the concurrency model: one SSE connection, one `/api/portfolio` poll per 2s, sporadic trade/chat requests. Justifies the single-worker, single-writer design. | brief (target statement); NFR-10/NFR-11 |
| A2 | Host is a standard desktop/laptop (macOS/Linux/Windows) with Docker Desktop and ≥ 2 vCPU / 4 GB free memory. | Sizes the container; no resource reservations are needed beyond a stock dev machine. | industry norm for Docker Desktop + Playwright (named source: Docker Desktop system requirements) |
| A3 | LLM response latency stays **qualitative** ("fast enough for a loading indicator"); no numeric p95 SLO is set. | The design derives no LLM timeout budget from a hard number; the single LLM timeout is a sane safety ceiling, not an SLO. | PRD NFR-3; constitution `TODO(NFR-3-SLO)` |
| A4 | No LLM cost ceiling is set for v1. | Cost estimate for the chat path is stated `UNVERIFIED` rather than priced. | PRD §11 Open Question (ADR-008) |
| A5 | "No rounding" in FR-8/EC-4 means *never round to cents and never round the weighted average's intermediate terms* — not arbitrary-precision storage. All money/quantity arithmetic is done in Python `decimal.Decimal` at the application layer; values persist as SQLite `REAL` (IEEE-754 double, ~15–16 significant digits). | Settles the money/data-handling boundary the task calls out; avoids float drift in cash/avg-cost math while honoring the pinned `REAL` schema (idea.md §7). | PRD FR-8, EC-4; idea.md §7; constitution Principle IV |
| A6 | Peak request rate = one SSE consumer at one event per tracked ticker per ~500ms cycle (~2 events/s *per ticker*; ~20 events/s for the 10-ticker default watchlist, up to ~40 events/s with open positions), `/api/portfolio` re-fetch every 2s (~0.5 req/s), plus sporadic trade/chat (< 1 req/s). | Sizes the process; uvicorn single worker is over-provisioned for this. | brief (§NFR baseline); PRD FR-4, NFR-1; sprint S-5 US-16 |
| A7 | Massive/Polygon pricing is `UNVERIFIED`; only the free tier (5 calls/min, ~15s poll) is evidenced in the idea doc. | Size/pricing of the optional real-data mode is left open. | idea.md §6; `UNVERIFIED` |
| A8 | OpenRouter → Cerebras per-token cost is `UNVERIFIED` (no live pricing page fetched; per the dispatch rules). | Chat-path cost is not claimed as a number. | `UNVERIFIED` (no browser / pricing page) |

### NFRs

| Area | Target | Basis |
|---|---|---|
| Throughput (avg/peak) | One user: one SSE connection pushing one event per tracked ticker per ~500ms (~2 events/s per ticker; ~20 events/s for 10 tickers, ~40 with positions) + ~0.5 req/s portfolio poll + sporadic trades/chat. No horizontal-scaling requirement | brief; PRD NFR-11; `ASSUMPTION A6` |
| Latency (p95 per critical path) | SSE price push every ~500ms; price flash fades ~500ms; API responses on loopback sub-100ms (`UNVERIFIED`, not measured — `ASSUMPTION`); LLM latency qualitative only (no number) | PRD NFR-1, NFR-2, NFR-3 (qualitative) |
| Availability (SLA/SLO) | No SLA — v1 success is functional completeness. Single host; correctness over uptime. | PRD NFR-13; NFR-11; Principle VII |
| Data durability & consistency | Trades atomic (cash+position+trade+snapshot in one transaction — no partial trade observable); SQLite durable across container restarts via bind mount | PRD NFR-4, NFR-5; Constitution Principle IV |
| Compliance / residency | None beyond the persistent simulator/"not financial advice" disclaimer; no PII, no auth, data lives on the user's own disk | PRD NFR-15, NFR-10; Constitution Principle III |

## 2. High-level architecture (REQUIRED)

Architecture style: a **single-process modular monolith** — one FastAPI/uvicorn process in one container that owns presentation (static export), API (REST + SSE), domain logic, the in-memory price cache, background tasks, and the only datastore. This is not a "cloud microservices-lite" compromise; it is the correct fit for NFR-9/NFR-11 (single container, no scaling, no networked DB) and it is what makes Constitution Principle II (one shared validation path) mechanically enforceable: the manual trade bar and the AI assistant invoke the *same Python function* in the *same process*, so they cannot diverge.

```mermaid
flowchart LR
    U((Trader)) -->|HTTP UI + SSE on 127.0.0.1:8000| TDA[Trade Digital Assistant]
    TDA -->|HTTP UI + SSE<br/>loopback, no TLS| U
    TDA -->|HTTPS 443| OR[OpenRouter -> Cerebras<br/>LLM]
    TDA -->|HTTPS 443<br/>optional| MV[Massive/Polygon API<br/>real market data]
```

```mermaid
flowchart TB
    subgraph HOST[Host machine - loopback only]
        subgraph CTR[Single Docker container - port 8000]
            FE[Next.js static export<br/>served by FastAPI]
            API[FastAPI process<br/>REST /api/* + SSE /api/stream/*]
            CACHE[(In-memory price cache<br/>latest/prev/timestamp per ticker)]
            BG[Background tasks<br/>GBM stepper or Massive poller<br/>30s snapshot writer]
            SQLITE[(SQLite file<br/>/app/db/trade-digital-assistant.db)]
            FE --> API
            API --> CACHE
            BG --> CACHE
            API --> SQLITE
            BG --> SQLITE
        end
        MOUNT[Bind mount<br/>./db -> /app/db] --> SQLITE
    end
    API -->|HTTPS 443| OR2[OpenRouter -> Cerebras]
    BG -->|HTTPS 443 optional| MV2[Massive/Polygon]
```

### 2.3 Network and subnet topology (REQUIRED for any cloud or on-prem target)

The target is a local, single-Docker-container host — so the cloud-topology sections from the template (VPC/VNet CIDRs, availability-zone placement, subnet tiers, NAT/egress gateways, peering, and the cloud cost tables) **do not apply**: there is no cloud account, no region, no AZ/subnet, and no per-zone or per-subnet placement to draw. Instead I draw the equivalent local topology below — the host, the published port, the container's process, the loopback boundary, and the bind-mounted volume — and I carry the same reconciliation discipline (every resource in §3.1 appears here; every edge here carries a flow ID from §4.2).

```mermaid
flowchart TB
    subgraph H["Host machine (single host, no cloud)"]
        BROWSER[Browser<br/>127.0.0.1 client]
        subgraph DOCKER["Docker daemon / bridge network"]
            subgraph CTR["Container: trade-digital-assistant"]
                PROC[uvicorn/FastAPI<br/>single worker<br/>0.0.0.0:8000 inside container]
                BG2[Background tasks<br/>GBM stepper | Massive poller | snapshot writer<br/>tracked = watchlist union open positions]
                CACHE2[(In-memory price cache)]
                DBFILE[(/app/db/trade-digital-assistant.db)]
                PROC --> CACHE2
                BG2 --> CACHE2
                PROC -->|F5 file I/O| DBFILE
                BG2 -->|F5 file I/O| DBFILE
            end
            PUB[Published port<br/>127.0.0.1:8000 -> container:8000]
            CTR --> PUB
        end
        MOUNT[Bind mount<br/>./db -> /app/db]
        MOUNT --> DBFILE
        BROWSER -->|F1 HTTP 8000| PUB
        BROWSER -->|F2 SSE 8000| PUB
        PROC -->|F3 HTTPS 443| EXT_LLM[(OpenRouter -> Cerebras)]
        BG2 -->|F4 HTTPS 443 optional| EXT_MD[(Massive/Polygon)]
    end
    PUB -->|loopback boundary: only 127.0.0.1 is published| BROWSER
```

The loopback boundary is the whole security perimeter: the container publishes only `127.0.0.1:8000` (not `0.0.0.0`), so nothing on the LAN reaches it; the only egress is the two outbound HTTPS calls (F3, F4).

## 3. Core component breakdown (REQUIRED)

| Component | Choice | Why (NFR or principle it serves) | Alternative | Framework reference |
|---|---|---|---|---|
| Edge / gateway | None — FastAPI + static file serving is the edge; no separate proxy or CORS layer | Single origin/port (NFR-9); frontend and `/api/*` share one origin so no CORS config (idea.md §10) | Next.js SSR behind a proxy / separate web server | ADR-002; Gateway Routing pattern (not needed) |
| Compute | One FastAPI/uvicorn process, **single worker** (no `--workers N`) | In-memory price cache, GBM/poller, and snapshot writer must be single-tenant in-process; multi-worker would fork duplicate caches/tasks and contend on one SQLite file (violates NFR-11) | uvicorn `--workers 4`; separate backend container | Compute Resource Consolidation; NFR-11; ADR-004 |
| Storage | SQLite single file, WAL mode, one write connection on a dedicated worker thread (off-loop) | Atomic multi-table trade transaction (NFR-4); durable across restarts via bind mount (NFR-5); zero-config single-user (NFR-10/11); blocking SQLite I/O never stalls the event loop (ADR-013) | PostgreSQL; named volume (rejected — FR-30 requires bind mount); synchronous SQLite on the loop | ADR-003; ADR-013; Valet Key n/a |
| Caching | In-memory dict keyed by ticker (latest/prev/ts/direction), one writer (market-data task), many readers (SSE) | FR-5b: one shared cache; SSE never triggers its own backend fetch; forward-compatible with multi-user (idea.md §6) | Per-client fetch; Redis (out of scope: networked service violates NFR-9) | Cache-Aside / Publisher-Subscriber; FR-5b |
| Messaging | SSE (`GET /api/stream/prices`) for server→client push; in-process asyncio tasks otherwise | One-way push is all that's needed; no bidirectional complexity (ADR-001) | WebSockets; message broker (out of scope) | ADR-001; Publisher/Subscriber |
| Background work | asyncio tasks started in the FastAPI lifespan (GBM/massive stepper ~500ms, snapshot writer 30s + post-trade), supervised in-process (catch-and-continue + capped-backoff restart) | Price cadence (NFR-1) and snapshot cadence (FR-13) with no external scheduler (NFR-9); a dead task self-heals instead of silently freezing the UI | Celery/Redis queue (rejected: adds a networked dependency); unsupervised tasks (rejected: a silent death poisons the product) | Scheduler Agent Supervisor (simplified, in-process) |
| LLM integration | LiteLLM → OpenRouter → Cerebras, `openrouter/openai/gpt-oss-120b`, structured output, no streaming, `LLM_MOCK=true` substitution point, single 60s safety ceiling | Fast-enough inference that a loading indicator suffices (NFR-3); deterministic zero-cost tests (Constitution VI); a hung provider call cannot wedge the handler | Token streaming; self-hosted/local model; no timeout | ADR-008; Retry/Timeouts for the outbound call |

### 3.1 Cloud resource inventory (REQUIRED)

Because there is no cloud account, this records the **local resources** the container creates or depends on. Every item appears in the §2.3 diagram; "network placement" is expressed as loopback/container-internal rather than VPC/subnet/CIDR.

| # | Resource | Service / SKU | Region / zone | Network placement | Size and count | Scaling and HA | IaC module | Basis |
|---|---|---|---|---|---|---|---|---|
| R1 | Host machine (user's own) | Physical/laptop | n/a (local) | Loopback origin | ≥ 2 vCPU / 4 GB (A2) | None | — | `ASSUMPTION A2` |
| R2 | Docker image `trade-digital-assistant` | Multi-stage: Node 20 slim → Python 3.12 slim | n/a | Container bridge | 1 image | None (single instance) | `Dockerfile` | idea.md §11; FR-30 |
| R3 | FastAPI/uvicorn process (serves static + `/api/*` + SSE) | Python 3.12 / uvicorn | n/a | `0.0.0.0:8000` inside container; published `127.0.0.1:8000` only | 1 process, 1 worker | None | backend `app/main.py` | brief; ADR-004; FR-30 |
| R4 | In-memory price cache | Python dict + asyncio lock | n/a | in-process (not networked) | 1 instance | None | `backend/market_data/cache.py` | FR-5b |
| R5 | Background task: market-data stepper (simulator or Massive poller) | asyncio task, supervised (capped-backoff restart) | n/a | in-process | 1 writer task | Self-heals via restart | `backend/market_data/` | FR-2 / FR-3 |
| R6 | Background task: portfolio snapshot writer | asyncio task, supervised | n/a | in-process | 1 task (30s cadence + post-trade) | Self-heals via restart | `backend/snapshots/` | FR-13 |
| R7 | SQLite database file | SQLite, WAL mode; one writer connection confined to a dedicated worker thread | n/a | bind mount `./db` → `/app/db` | 1 file `trade-digital-assistant.db` | None | `backend/db/` | FR-30, FR-31; NFR-5; ADR-013 |
| R8 | Bind mount `db/` | Docker bind mount (not named volume) | n/a | host path → container path | 1 mount | Copy/back up the file is the DR story | start/stop scripts | FR-30; idea.md §11 |
| R9 | `.env` (secrets: `OPENROUTER_API_KEY`, optional `MASSIVE_API_KEY`, `LLM_MOCK`) | env file, gitignored | n/a | read via `--env-file` | 1 file | None | `.env.example` committed | idea.md §5 |
| R10 | Start/stop scripts (mac/Linux + Windows) | shell / PowerShell | n/a | host | 4 scripts | Idempotent | `scripts/*` | FR-32 |
| R11 | E2E test infra | `test/docker-compose.test.yml` (app service + Playwright container, `LLM_MOCK=true`, simulator mode) + host-scripted restart scenario (US-33) | n/a | separate test compose + host loopback | 1 compose file; Playwright uses `mcr.microsoft.com/playwright` (exact tag pinned in the compose file); app reachable at `http://app:8000` in-network and `127.0.0.1:8000` on host | Per-run, ephemeral | `test/` | idea.md §12; KR1.1–1.2; KR1.3 |

### 3.2 Software architecture (REQUIRED)

This is the part an implementer builds against. It is deliberately **not** a microservice decomposition — it is the module map of a single-process modular monolith whose service boundaries are enforced by import direction and by the shared-validation rule (Constitution Principle II), not by network calls.

**Layers and modules (layering rule: down-stream only).** Dependency direction is strictly `api/routers → domain services → (market_data | llm | db)`. Routers never touch SQLite or the LLM directly; domain services never import router code; nothing below the domain layer may import a router.

| Module | Single responsibility | Public interface |
|---|---|---|
| `app/` | FastAPI app factory, lifespan (start background tasks + supervisor, lazy DB init, graceful shutdown), router registration, conditional static-file mount | `create_app()` |
| `api/health` | Liveness probe only (no task-state reporting — FR-33, NFR-13) | `GET /api/health` (FR-33) |
| `api/portfolio` | Portfolio read + trade entry | `GET /api/portfolio` (FR-12), `POST /api/portfolio/trade` (FR-6), `GET /api/portfolio/history` (FR-13) |
| `api/watchlist` | Watchlist read/mutate | `GET /api/watchlist`, `POST /api/watchlist` (FR-5 idempotent), `DELETE /api/watchlist/{ticker}` (FR-34 404) |
| `api/stream` | SSE feed | `GET /api/stream/prices` (FR-4) |
| `api/chat` | Chat turn entry + history | `GET /api/chat` (FR-28), `POST /api/chat` (FR-22..27) |
| `trading/` | **The shared validation+execution path** (Principle II) | `validate_trade(ticker, qty, side, portfolio, price) -> TradeValidationError | None`; `execute_trade(...) -> TradeResult` — invoked by `api/portfolio` *and* `chat/` |
| `watchlist/domain` | Shared watchlist rules | `add_ticker(...)`, `remove_ticker(...)`, `WatchlistNotFoundError` (single message source for 404 — sprint S4 US-26) |
| `portfolio/` | Valuation/positions read model; cash & unrealized P&L | `get_portfolio()`, `unrealized_pnl = (price - avg_cost)*qty` (FR-12) |
| `market_data/` | One interface, two implementations, one shared cache; owns the **tracked-ticker set = watchlist ∪ open positions** | `MarketDataProvider` protocol; `factory()` selects simulator vs Massive by `MASSIVE_API_KEY` (FR-1); `cache` read/write (FR-5b) |
| `market_data/simulator/` | GBM with per-ticker drift/vol, sector correlation, 2–5% events, ~500ms steps, over the tracked-ticker union | conforms to `MarketDataProvider` (FR-2); pure `step()` math (seeded; no `sleep`) |
| `market_data/massive/` | REST polling of union of watchlist+open-position tickers, tier-governed interval | conforms to `MarketDataProvider` (FR-3); rate-limit → skip cycle, retry next poll (EC-9, resolved) |
| `stream/` | Reads cache, emits `{ticker,price,previous_price,timestamp,direction}` on cadence for the tracked-ticker union; bounded coalescing queue per client; disconnect cleanup | SSE generator for `api/stream` (FR-4) |
| `chat/` | Turn orchestration: assemble context → call LLM → parse → execute actions in order via `trading/` + `watchlist/domain` → build envelope → persist | `post_chat(message) -> envelope` (FR-22..27) |
| `llm/` | LiteLLM/OpenRouter/Cerebras client + structured-output schema + `LLM_MOCK=true` mock provider + 60s safety ceiling | `complete(context, history, message) -> {message, trades[], watchlist_changes[]}` or schema error (FR-23, FR-29, FR-29b) |
| `snapshots/` | Snapshot writer (30s + after each trade) | `record_snapshot()` (FR-13) |
| `db/` | Schema DDL, lazy-init + seed (idempotent, guarded), single worker thread owning the writer connection, transaction helper | `init_db()`, `query()`, `run_in_transaction(fn)` (FR-31, NFR-4, ADR-013) |

Test modules — `backend/tests/**` (pytest), `frontend/**/*.test.*` (vitest + React Testing Library), `test/**` (Playwright) — are not part of the deployable; they map onto the modules above and are specified in §3.3 (REQUIRED).

**Frontend (static export, no SSR, no backend runtime per ADR-002).** Next.js + TypeScript built with `output: 'export'`; a thin API client and an `EventSource` hook with connection-state (green/yellow/red) are the only couplings to the backend.

| Module | Responsibility |
|---|---|
| `components/watchlist/` | Ticker grid: price + flash (~500ms) + change% + client-accumulated sparkline; add/remove controls (FR-15, FR-5) |
| `components/header/` | Live total value + cash (poll `/api/portfolio` every 2s) + connection dot (FR-21) |
| `components/chart/`, `components/heatmap/`, `components/positions/`, `components/pnlchart/`, `components/tradebar/` | Main chart, weight×P&L treemap, positions table, P&L line, manual trade bar (FR-16..20) |
| `components/chat/` | Chat panel: loading indicator (no streaming), envelope rendering with inline confirmations/failures (FR-25, FR-27) |
| `components/disclaimer/` | Persistent simulated-money / not-financial-advice disclaimer (FR-21b, NFR-15) |
| `lib/api.ts`, `lib/use-sse.ts` | API client + SSE/EventSource state |

**Services and boundaries** (single deployable unit, so "boundaries" are module contracts not network contracts): every error uses the uniform `{"error": "..."}` body with HTTP 400 (404 for not-found), byte-identical between the trade bar and the chat executor because both call `trading.validate_trade` / `watchlist.domain` (Principle II; FR-35). The AI's execution surface is not a second path — it is a second *caller* of the same functions.

**Data model** (entities, owner, consistency rule — from idea.md §7):
- `users_profile(id, cash_balance REAL, created_at)` — one row `id="default"`, cash `10000.0`.
- `watchlist(id, user_id="default", ticker, added_at)` — `UNIQUE(user_id, ticker)`.
- `positions(id, user_id, ticker, quantity REAL, avg_cost REAL, updated_at)` — `UNIQUE(user_id, ticker)`; row deleted (not zeroed) when qty → 0; re-buy is a fresh `INSERT` (FR-10, EC-5).
- `trades(id, user_id, ticker, side, quantity REAL, price REAL, executed_at)` — append-only, never pruned (NFR-6).
- `portfolio_snapshots(id, user_id, total_value REAL, recorded_at)` — 30s cadence + post-trade; never pruned (FR-13, NFR-6).
- `chat_messages(id, user_id, role, content, actions TEXT/JSON, created_at)` — actions inline JSON (not foreign keys) so a turn renders from one row (idea.md §7).
- Consistency rule: one trade = one SQLite transaction touching `users_profile`, `positions`, `trades`, `portfolio_snapshots` together — all-or-nothing (NFR-4). Watching and holding are independent (FR-11, EC-11): removing a ticker from the watchlist never touches its position, and open-position tickers keep streaming — the tracked-ticker set is the **union** of watchlist and open positions, which the `market_data/` writer and the `stream/` reader both observe.

**Cross-cutting:**
- **Configuration/secrets:** `.env` at the repo root, mounted via `--env-file`, never baked into the image; `MASSIVE_API_KEY` presence selects the market-data backend at startup (FR-1); `LLM_MOCK=true` swaps the LLM provider only.
- **Concurrency & blocking I/O:** one event loop (ADR-010) must stay non-blocking: all SQLite calls are dispatched off the loop to a single DB worker thread behind the asyncio writer lock, via `db.query` / `db.run_in_transaction` (ADR-013, consistent with ADR-012's single-writer WAL + `synchronous=NORMAL`); the price cache is guarded by an asyncio lock with one writer task and many readers.
- **Transactions:** single writer connection on the worker thread, serialized behind the asyncio lock; WAL journal; `busy_timeout` set; a trade's four writes (cash + position + trade + snapshot) are one explicit `BEGIN…COMMIT` (ADR-012, ADR-013).
- **Money arithmetic:** all cash/quantity/avg-cost math in `decimal.Decimal`; `REAL` storage; avg-cost formula exact per FR-8 (ADR-011 below).
- **Error handling:** typed `TradeValidationError` carries the exact message (sprint S3 US-8); routers map it to 400 `{"error"}`; chat executor catches per-action and appends to `errors[]` (FR-24/25). LLM schema-parse failure → generic assistant error, zero actions (FR-29b).
- **Retries/timeouts:** outbound LLM call gets one 60s safety ceiling (§5 — a ceiling, not an SLO; does not amend `TODO(NFR-3-SLO)`); no auto-retry of a failed trade; Massive rate-limit → skip cycle (EC-9); SSE relies on native `EventSource` reconnect (NFR-7) plus a bounded, coalescing per-client queue (no unbounded buffering).
- **Background-task supervision:** each lifespan task (market-data stepper, snapshot writer) is wrapped by an in-process supervisor: a transient per-cycle error is logged at WARNING and skipped (catch-and-continue); an unhandled exception is logged at ERROR with traceback and the task is restarted with capped exponential backoff (1s → 30s cap, max ~5 consecutive restarts before the task is marked dead). `/api/health` stays a liveness probe (FR-33): task death is surfaced via logs and is self-evident in the UI (frozen prices / red connection dot), not through the health contract (NFR-13, Principle VII).
- **Graceful shutdown:** on SIGTERM the lifespan stops the SSE generators, stops accepting new work, waits (bounded, ≤5s) for the in-flight trade transaction to reach COMMIT, cancels background tasks after the current cycle, closes the DB connection (final checkpoint), then exits 0 — no half-applied trade (NFR-4, Principle IV).

**Tech stack** (versions generic; exact pins live in the lockfiles, `UNVERIFIED` here): Python 3.12, FastAPI, uvicorn, `uv` for deps (ADR-005), SQLite (WAL), LiteLLM (ADR-008); Next.js + TypeScript static export (ADR-002), Tailwind CSS, Lightweight Charts or Recharts (idea.md §10), native `EventSource`; pytest, vitest + React Testing Library, Playwright (idea.md §12, §3.3).

```mermaid
flowchart TB
    subgraph FE["frontend/ (static export)"]
        UI[SPA: watchlist, header, chart, heatmap, positions, tradebar, pnlchart, chat, disclaimer]
        APIC[lib/api.ts]
        SSEC[lib/use-sse.ts<br/>EventSource + green/yellow/red state]
    end
    subgraph BE["backend/ FastAPI (one process)"]
        subgraph RT["api routers"]
            HEALTH[/api/health/]
            PORTFOLIO[/api/portfolio* + /history/]
            WATCHLIST[/api/watchlist* /]
            STREAM[/api/stream/prices SSE/]
            CHAT[/api/chat* /]
        end
        subgraph DOM["domain services"]
            TRADING[trading/<br/>validate_trade + execute_trade]
            WLDOM[watchlist/domain]
            PFSVC[portfolio/<br/>valuation + P&L]
            CHATSV[chat/<br/>orchestrate + envelope]
            LLM[llm/<br/>LiteLLM schema mock + 60s ceiling]
        end
        subgraph MD["market data"]
            IFACE[MarketDataProvider protocol + factory + cache<br/>tracked = watchlist union positions]
            SIM[simulator GBM]
            MAS[massive REST]
        end
        subgraph PERS["persistence"]
            DBM[db/<br/>schema lazy-init seed<br/>query + run_in_transaction<br/>worker thread]
            SNAP[snapshots/<br/>30s + post-trade]
            SQLITE[(SQLite WAL<br/>/app/db/trade-digital-assistant.db)]
        end
    end
    UI --> APIC
    UI --> SSEC
    APIC --> PORTFOLIO
    APIC --> WATCHLIST
    APIC --> CHAT
    SSEC --> STREAM
    PORTFOLIO --> TRADING
    CHAT --> TRADING
    CHAT --> WLDOM
    CHAT --> LLM
    TRADING --> PFSVC
    TRADING --> DBM
    WLDOM --> DBM
    PFSVC --> DBM
    SNAP --> DBM
    STREAM --> IFACE
    IFACE --> SIM
    IFACE --> MAS
    DBM --> SQLITE
    SNAP --> SQLITE
    LLM -->|HTTPS 443| OUTLLM[(OpenRouter -> Cerebras)]
    MAS -->|HTTPS 443 optional| OUTMD[(Massive/Polygon)]
```

Note the load-bearing edge: `CHAT --> TRADING` and `PORTFOLIO --> TRADING` both point at the *same* `trading/` module — this is Constitution Principle II drawn as a dependency. (The test modules in §3.3 exercise these modules through the seams marked below.)

### 3.3 Test architecture (REQUIRED)

Constitution VI (plus idea.md §12, FR-29, KR1.1–1.2, KR3.1–3.3) requires three layers — backend pytest, frontend component tests, and Playwright E2E with `LLM_MOCK=true` — and they gate delivery. This subsection makes the strategy concrete and ties each layer to the modules in §3.2.

**Test layers → modules:**

| Layer | Tooling | Covers (module(s) from §3.2) | Key assertions |
|---|---|---|---|
| Backend unit/integration | pytest (in `backend/tests/`, run `uv run pytest`) | `db/` — schema, seed, lazy-init, 0-byte-file re-init, guarded concurrent init (EC-16, FR-31); `market_data/` — GBM math, sector correlation, 2–5% events, Massive response parsing (mocked HTTP), interface conformance (ADR-007), cache single-writer/multi-reader (FR-5b); `trading/` + `portfolio/` — avg-cost (FR-8/9), position delete-not-zero (FR-10), short-sell/overspend validation (FR-7/14), atomic transaction (NFR-4); `llm/` — structured-output parse across all schema branches, malformed response → zero actions (FR-29b); `chat/` — envelope (FR-25), per-action independence (FR-24/NFR-8), persist-before-respond (FR-26); `api/*` routers — status codes, response shapes, uniform `{"error"}` body | KR3.2: `LLM_MOCK=true` covers 100% of documented schema branches; KR3.3: zero validation bypasses under adversarial/malformed output |
| Frontend component | vitest + React Testing Library (in `frontend/**/*.test.*`) | `components/watchlist`, `components/header`, `components/tradebar`, `components/positions`, `components/heatmap`, `components/pnlchart`, `components/chat`, `components/disclaimer`, `lib/use-sse.ts` | Price flash triggers/resets on rapid updates; watchlist CRUD incl. idempotent duplicate-add (FR-5) and 404 remove (FR-34); header value/cash/connection-dot states; chat envelope renders success/failure/persistence-error distinctly from `message` (FR-25); loading state (no spinner timeout) |
| E2E | Playwright (in `test/`, via `test/docker-compose.test.yml`) | full packaged stack (Sprint 9 image), all `LLM_MOCK=true` and simulator mode | KR1.1 fresh-start; the 6 KR1.2 scenarios (watchlist CRUD, buy, sell, heatmap/P&L render, AI chat trade, SSE reconnection); KR1.3 restart durability (US-33) |

**Test seams (no parallel code path):**
- **Market data — `MarketDataProvider` protocol (ADR-007).** A `FakeMarketDataProvider` (scripted prices) and the real simulator both write into the *same* shared cache. The simulator's GBM math is pure — `step(seed_params, dt)` with an injected RNG seed and no `time.sleep` — so tests call it directly for deterministic prices; the ~500ms cadence belongs to the task loop, not the math. This proves "two implementations stay behaviorally conformant" without a second code path.
- **LLM — `LLM_MOCK=true` substitutes ONLY the provider call.** The flag swaps `llm.complete` (the LiteLLM/OpenRouter call) for a deterministic fixture provider; the `chat/` orchestrator, validation, execution, envelope, and persistence run unchanged and **unaware** of the mock (Principle II, FR-29, EC-15). It is not a parallel validation path — a mocked overdraw still passes through `trading.validate_trade` and lands in `errors[]` (EC-15).
- **DB — real SQLite, temporary file, never mocked.** A pytest fixture creates a throwaway `tmp_path` DB file and runs the real `init_db()` + `run_in_transaction`/`query` against it, so the off-loop writer path (ADR-013), WAL, and lazy-init are exercised, not duck-typed. The fixture also covers "0-byte file = missing → lazy-init" and "guarded concurrent first-request init" (US-35).

**Mechanical proof of the shared-validation guarantee (KR3.1, FR-35):** a test drives the *same* invalid trade (over-sell, and separately overspend) through `POST /api/portfolio/trade` and through the chat executor (with an `LLM_MOCK` fixture returning that trade), and asserts the error text is **byte-identical** and the HTTP body identical across both surfaces. This is the automated, deterministic instance of "manual and AI trades cannot diverge", and it closes KR3.1 and KR3.3 in Sprint 10 (US-30).

**E2E topology:**
- `test/docker-compose.test.yml` defines service `app` (the Sprint 9 multi-stage image, `environment: LLM_MOCK=true`, no `MASSIVE_API_KEY` → simulator) with the production-identical bind mount `./db:/app/db`, and service `playwright` (`mcr.microsoft.com/playwright`, exact tag pinned in the compose file; `depends_on: app` with health), running the suite against base URL `http://app:8000` (in-network) — port `8000` is also mapped so a host browser / local runner can hit `127.0.0.1:8000`. The bind mount deliberately matches the production path so the persistence-under-test is the real one.
- The restart-durability test (US-33, KR1.3) does **not** run inside compose: it captures baseline state via the API (after trades + at least one 30s snapshot), restarts through the real `scripts/start_*`/`stop_*`, and asserts field-for-field identity — proving the bind mount survives and lazy-init does not re-seed (EC-16). Its scope is restart-after-trade-completion (mid-syscall kill is SQLite/WAL's own responsibility, per US-33's scope boundary).

**Milestone gate (PRD §9 M1–M4; no coverage % invented beyond KR3.2):**

| Milestone | Gate (must pass before the next milestone starts dependent work) |
|---|---|
| M1 — market data + portfolio engine via API | Backend pytest: `db/`, `market_data/`, `trading/`+`portfolio/`, and API-route contract tests (portfolio, watchlist, stream, health) |
| M2 — frontend UI against M1's API | Frontend component tests for watchlist/header/tradebar/positions/heatmap/pnlchart/disclaimer |
| M3 — AI chat assistant | Backend pytest for `llm/` (100% schema-branch under `LLM_MOCK`, KR3.2) and `chat/`; KR3.1 byte-identical error-text test; KR3.3 no-bypass tests; component tests for the chat panel |
| M4 — Dockerized + E2E | Full Playwright suite against the packaged container (`LLM_MOCK=true`): KR1.1 fresh-start, 6/6 KR1.2 scenarios, KR1.3 restart durability (US-33) |

## 4. Data flow and security architecture (REQUIRED)

### 4.1 Critical paths

**Read path — price streaming (must feed every panel at ~500ms):**

```mermaid
sequenceDiagram
    participant B as Browser (EventSource)
    participant FE as /api/stream/prices
    participant C as Shared price cache
    participant MDP as MarketDataProvider (simulator|massive)
    MDP->>C: write latest+prev+ts+dir (~500ms)<br/>for tracked ticks (watchlist union open positions)
    B->>FE: GET /api/stream/prices (SSE)
    loop every cadence
        FE->>C: read tracked tickers (watchlist union open positions)
        C-->>FE: ticker, price, prev, ts, direction
        FE-->>B: SSE event (one per ticker, ~2 events/s per ticker)
    end
    Note over B: EventSource auto-reconnects on drop (NFR-7)
```

SSE lifecycle constraints, stated for the implementer:
- **Client disconnect / cleanup:** the generator checks `request.is_disconnected()` each cycle; on disconnect it stops emitting and yields its per-client slot (no leak). The only per-client state is the connection slot itself — prices live in the one shared cache (FR-5b), never fetched per client.
- **Slow client (no unbounded buffering):** each client gets a bounded, coalescing queue (capacity 1, drop-oldest, keep-latest snapshot). A client that cannot keep up misses ticks rather than growing server memory; `EventSource` reconnects and each event carries the full latest state, so a missed tick is harmless.
- **Stream scope (EC-11, FR-11):** the market-data writer simulates/polls and the stream emits for the **tracked-ticker union** = watchlist ∪ open positions, so a ticker removed from the watchlist but still held keeps streaming. Design requires this union; the implementation lands incrementally — Sprint 2 streams watchlist tickers only (its documented scope), and Sprint 3 (positions/trading) extends the tracked-ticker set to open positions and closes EC-11, with a regression test (remove-from-watchlist while holding → still streaming).

**Write path — trade execution (must never lose, duplicate, or half-apply):**

```mermaid
sequenceDiagram
    participant B as Browser (trade bar)
    participant R as POST /api/portfolio/trade
    participant V as trading.validate_trade
    participant X as trading.execute_trade
    participant D as db.run_in_transaction (worker thread)
    participant DB as SQLite (WAL, single writer)
    B->>R: {ticker, quantity, side}
    R->>V: validate (short-sell / overspend / unknown ticker)
    alt invalid
        V-->>R: TradeValidationError(message)
        R-->>B: 400 {"error": message}
    else valid
        R->>X: execute(fill at cached price)
        X->>D: run_in_transaction (off-loop, under writer lock)
        D->>DB: BEGIN; cash + position upsert/delete + trade + snapshot; COMMIT
        D-->>X: TradeResult
        X-->>R: TradeResult
        R-->>B: 200
    end
```

**Chat auto-execution path — proves Principle II (same functions, independent per action):**

```mermaid
sequenceDiagram
    participant B as Browser (chat panel)
    participant R as POST /api/chat
    participant L as llm.complete (or LLM_MOCK)
    participant E as chat executor
    participant V as trading.validate_trade / watchlist.domain
    B->>R: message
    R->>L: context + history + schema (single 60s ceiling)
    alt timeout / provider down
        L-->>R: 502 {"error": "assistant unavailable"} — nothing stored
    else response
        L-->>R: {message, trades[], watchlist_changes[]}
        loop each action in order
            R->>E: execute action
            E->>V: same shared validate/execute (NOT a copy)
            alt success
                V-->>E: applied
            else failure
                V-->>E: error text (byte-identical to manual path)
            end
            E-->>R: per-action result
        end
        R-->>B: 200 {message, trades_executed[], watchlist_changes_applied[], errors[]}
    end
    Note over E: one failed action does not block the next (NFR-8)
```

**Graceful shutdown path (no half-applied trade, NFR-4 / Principle IV):**

```mermaid
sequenceDiagram
    participant S as SIGTERM (docker stop)
    participant LF as FastAPI lifespan
    participant D as db worker thread
    S->>LF: stop
    LF->>LF: stop SSE generators + accept no new work
    LF->>D: await in-flight run_in_transaction (≤5s)
    alt transaction in flight
        D-->>LF: COMMIT (or ROLLBACK on failure)
    end
    LF->>LF: cancel background tasks (after current cycle)
    LF->>D: close writer connection (final WAL checkpoint)
    LF-->>S: exit 0
    Note over D: an interrupted write rolls back via WAL/journal —<br/>never half-applied; the client sees connection reset, no 200
```

| Layer | Control |
|---|---|
| Identity & access (least privilege) | None by design (NFR-10): no auth/session — the "identity" is the single local user; loopback binding is the only access control. |
| Service-to-service (mTLS / workload identity) | n/a — one process, no inter-service network calls. Outbound LLM/Massive calls are standard HTTPS with API keys. |
| Network (zero trust, segmentation) | Publish `127.0.0.1:8000` only (not `0.0.0.0`); no inbound exposure. Container has no other published ports. |
| Secrets | `OPENROUTER_API_KEY`, `MASSIVE_API_KEY` live in gitignored `.env`, injected via `--env-file`, never committed; `LLM_MOCK` is non-secret config. |
| Data (encryption, classification) | Simulated money only (Principle III); no PII; data at rest on user's own disk (SQLite file). No encryption-at-rest beyond host FDE (out of scope for local single-user). |
| Detection & audit | No telemetry (NFR-13, Principle VII). Health endpoint (`/api/health`) is the liveness-only operational signal; background-task failures are logged (WARNING transient / ERROR unexpected) by the in-process supervisor — no metrics emitted; SQLite integrity is the guardrail checked by the restart test (KR1.3). |

### 4.2 Network traffic matrix (REQUIRED)

| Flow | From | To | Protocol & port | Direction | Encryption | Auth | Allowed by | Peak volume | Basis |
|---|---|---|---|---|---|---|---|---|---|
| F1 | Browser (host loopback) | FastAPI container | HTTP, TCP 8000 | inbound | none (loopback) | none (NFR-10) | `-p 127.0.0.1:8000:8000` publish | ~0.5 req/s (portfolio poll) | FR-30; A6 |
| F2 | Browser (host loopback) | FastAPI SSE endpoint | HTTP/SSE, TCP 8000 (long-lived) | inbound | none | none | same publish rule | ~2 events/s per ticker (≈20/s for 10 ticks, ~40/s with positions); 1 connection | FR-4, NFR-1 |
| F3 | FastAPI (chat) | OpenRouter → Cerebras | HTTPS, TCP 443 | outbound egress | TLS | `OPENROUTER_API_KEY` bearer | container egress allow | per chat turn; `UNVERIFIED` | ADR-008; A8 |
| F4 | Massive poller task | Massive/Polygon API | HTTPS, TCP 443 | outbound egress | TLS | `MASSIVE_API_KEY` | container egress allow; only when key set | free tier 5 calls/min; paid `UNVERIFIED` | FR-3; A7 |
| F5 | FastAPI + snapshot task (in-process) | SQLite file | File I/O (not a socket) | in-process | n/a (host FS) | none | bind mount `./db` → `/app/db` | write per trade + 1/30s | FR-30, FR-13 |

Anything not listed above is denied by the loopback-only publish (no other ports published; no LAN exposure).

## 5. Resilience and disaster recovery (REQUIRED)

| Failure | Design response | RTO | RPO |
|---|---|---|---|
| Process/crash or stop | Restart via idempotent `scripts/start_*`; lazy-init does not re-seed existing data (EC-16); bind mount survives because `stop` never removes `db/` | seconds (manual one command) | 0 (all committed state in the bind-mounted file) |
| Graceful shutdown (SIGTERM) mid-trade | Lifespan drains the in-flight `run_in_transaction` (≤5s, inside Docker's 10s SIGTERM→SIGKILL grace): it COMMITs or ROLLBACKs on the worker thread; an interrupted write rolls back via WAL/journal — never a half-applied trade (NFR-4, Principle IV); then tasks cancel and the connection closes with a final checkpoint | ≤5s to exit | 0 partial state |
| Background task raises (market-data stepper / Massive poller) | Transient per-cycle error: logged WARNING, skip cycle, continue. Unexpected error: logged ERROR, task restarted with capped exponential backoff (1s→30s cap, ~5 restarts before marked dead). Cache is ephemeral and rebuilt; ledger unaffected | next cycle (≤ backoff) | n/a (cache lags, ledger unaffected) |
| Background task raises (30s snapshot writer) | Same supervised policy; a missed interval is a single missing P&L point (cosmetic — snapshots are derived, trades are the ledger) | next 30s interval | n/a (one missing snapshot point) |
| Dependency outage (OpenRouter/Cerebras down) or LLM call exceeds the 60s ceiling | `POST /api/chat` returns 502 `{"error": "The assistant is unavailable right now — please try again"}`, stores nothing (no `chat_messages` row, no actions — actions only run after a complete parse); the user's draft stays in the panel to resend (US-17). Core trading/market-data unaffected; `LLM_MOCK=true` decouples tests. The 60s ceiling is a safety bound, not an SLO (A3) | chat-only degraded until provider recovers | n/a (no chat write) |
| Dependency outage (Massive poll/rate-limit) | Skip that cycle, retry next scheduled poll, no error surfaced (EC-9, resolved); simulator unaffected | real-data lag of one poll interval | n/a (cache lags, ledger unaffected) |
| SSE client disconnect / slow client | Generator checks `request.is_disconnected()` and stops emitting, releasing the slot; a slow client's bounded coalescing queue (cap 1, drop-oldest) prevents unbounded buffering; `EventSource` reconnects (NFR-7) | reconnect per `EventSource` retry | n/a (cache is the source of truth) |
| Region/zone loss | n/a — single host. The "region" is the user's machine; the DR story is copying the `db/` file (FR-30 makes it a plain, inspectable file) | restore = copy file back + restart | since last manual copy |
| Data corruption / bad deploy | SQLite WAL/journal rollback within a transaction (NFR-4); restart durability is proven field-for-field by the Sprint 10 US-33 E2E test; manual backup = copy `db/trade-digital-assistant.db` | depends on backup frequency | depends on backup frequency |

RPO/RTO are not contractual SLAs — v1 success is functional completeness (NFR-13), so these are practical recovery measures, not targets. `/api/health` deliberately stays a liveness-only probe (returns success while the app serves traffic normally — FR-33, US-24); it does not report task state, because FR-33/NFR-13 define health as process liveness and the constitution forbids adding instrumentation (Principle VII). A dead background task is observable through logs and the UI (frozen prices / red dot), and the supervisor self-heals it.

## 6. Trade-off matrix and cost (REQUIRED)

| Criterion | Option A (recommended): single container, one uvicorn worker, SQLite bind mount, in-process tasks | Option B: docker-compose frontend + backend containers | Option C: cloud App Runner / Render (idea.md §11 stretch) |
|---|---|---|---|
| Cost / month | $0 infrastructure (user hardware) + `UNVERIFIED` LLM usage | $0 infra, same LLM cost; more moving parts | VM/App Runner cost `UNVERIFIED` + egress + LLM |
| Latency | Loopback API sub-100ms (`UNVERIFIED`, A); SSE 500ms (NFR-1); LLM qualitative (NFR-3) | adds one network hop + proxy config | adds internet RTT to every call |
| Operational complexity | Lowest: one process, zero orchestration, one command | Higher: compose orchestration, cross-container networking/volumes | Highest: IaC, registry, secrets, deploys |
| Scaling path | None by design (NFR-11); single-user is correct, not a gap | Scales frontend independently (not needed) | Scales horizontally (explicitly v2) |
| Lock-in | Low: plain SQLite file, standard Docker | Low, plus compose file | Platform-specific (App Runner/Terraform) |
| Best when | v1: self-hosted, single-user, no auth, trustworthy ledger (matches NFR-9/10/11) | multi-service teams sharing one repo (not this solo build) | hosted multi-user v2 after DB migration |

Choose **Option A**. Options B and C are the named alternatives already rejected or deferred (ADR-004; PRD §9 Out of Scope) — listed for transparency, not re-litigated.

### Cost of the recommended option

| Item | Sizing | Estimate / month | Basis |
|---|---|---|---|
| Compute / network / storage | Local Docker on user hardware, loopback only | $0 | self-hosted; no cloud account (brief) |
| SQLite / bind mount | single file in `./db` | $0 | FR-30 |
| Docker / Docker Desktop | personal use | $0 (assumed personal license) | industry norm; not a charged SKU here |
| OpenRouter → Cerebras LLM usage | per chat turn, model `openrouter/openai/gpt-oss-120b` | `UNVERIFIED` — no ceiling stated (PRD §11 Open Q, ADR-008) | `ASSUMPTION A8` |
| Massive/Polygon (optional) | free tier 5 calls/min (15s poll); paid 2–15s | `UNVERIFIED` | idea.md §6; `ASSUMPTION A7` |
| **Total** | — | **$0 + LLM usage (UNVERIFIED)** | — |

No pricing page figures are claimed; anything that would need a live price lookup is `UNVERIFIED` per the dispatch rules.

## 7. Decisions (REQUIRED)

The nine accepted decisions (ADR-001 through ADR-009) live inline in PRD §8; ADR-010/011/012 are accepted by the owner (2026-10-10). All twelve are **cited, not re-decided** — this section adds only the one new system-level, costly-to-reverse choice that no sprint spec already pins. A second home under `docs/adr/` is intentionally not created.

### ADR-010: Single uvicorn worker (one process, one event loop) for the whole app

**Status:** Accepted
**Date:** 2026-10-10
**Deciders:** solution-architect (proposed for user/caller review)

**Context:** The price cache (FR-5b), the market-data stepper (FR-2/FR-3), and the snapshot writer (FR-13) are in-process by design, and SQLite is a single-writer datastore (ADR-003). uvicorn's default multi-worker mode would fork N independent price caches, N market-data steppers, and N snapshot writers, while N processes contend on one SQLite file — reproducing exactly the "concurrent instances / networked multi-writer" shape NFR-11 rules out, without providing any benefit to one user. The idea doc says "one FastAPI process" but no decision pins the *worker count*.

**Decision:** We will run exactly one uvicorn worker (`--workers 1`, the default) and carry all background work (market-data stepper, snapshot writer) as asyncio tasks on that one event loop. We will not add worker processes, a task queue, or a second container "for scaling."

**Consequences:**
- **Positive:** one price cache and one writer per process, exactly as FR-5b requires; single-writer SQLite stays single-writer; the shared validation path (Principle II) is a single callable in a single process, so manual and AI trades cannot diverge.
- **Negative:** a misbehaving background task can stall the loop (mitigated by the §5 supervisor and by keeping SQLite access off the loop via ADR-013, below); the app cannot absorb CPU-bound bursts by adding workers.
- **Neutral:** SSE + REST + tasks share one event loop — fine at the single-user baseline (A6), which is the only baseline v1 is sized to.

**Alternatives considered:** uvicorn `--workers 4`; a separate task-queue process (Celery/Redis) — both rejected for violating NFR-9/NFR-11 or adding a networked dependency, and both would fork the price cache.

### ADR-011: Money and quantity arithmetic in `decimal.Decimal`, persisted as SQLite `REAL`

**Status:** Accepted
**Date:** 2026-10-10
**Deciders:** solution-architect (proposed)

**Context:** FR-8/EC-4 demand real (fractional) values and *no rounding* of the avg-cost weighted average and cash math; idea.md §7 pins the schema types as `REAL`. SQLite has no true decimal type — `REAL` is IEEE-754 binary double, which can introduce drift in repeated money arithmetic. The persona's core requirement is "internally consistent portfolio math" (Principle IV). The tension: honoring "no rounding" as an arithmetic guarantee vs. the binary-floating storage type.

**Decision:** We will perform every cash, quantity, avg-cost, and P&L computation in Python `decimal.Decimal` (sufficient precision, no rounding to cents, no intermediate rounding of the weighted average in FR-8), and convert only for storage/transport as SQLite `REAL` (~15–16 significant digits). "No rounding" is interpreted as *no rounding to cents and no rounding of the avg-cost terms*, not as arbitrary-precision persistence.

**Consequences:**
- **Positive:** exact weighted-average and cash debit/credit within each request; satisfies FR-8/EC-4 and Principle IV without a schema migration (no migration step exists — FR-31).
- **Negative:** Decimal↔REAL conversion at the boundary re-introduces ~1e-15 representation error for fractional values beyond ~15 digits; if a future requirement demands exact sub-cent or very-high-precision persistence, the schema would move to TEXT/INTEGER storage (a v2 change, not a silent one).
- **Neutral:** quantities like 1/3 share cannot be stored exactly in REAL; this is accepted for v1 because the avg-cost formula's *terms* are computed exactly in Decimal before persistence.

**Alternatives considered:** store money as integer micros (breaks fractional shares × price = fractional dollars); store `TEXT` decimals (schema change away from the pinned REAL — out of scope for v1); naive `float` math throughout (rejected: reintroduces drift exactly where the persona's trust sits).

### ADR-012: SQLite in WAL mode with a single, lock-guarded writer connection

**Status:** Accepted
**Date:** 2026-10-10
**Deciders:** solution-architect (proposed)

**Context:** NFR-4 requires each trade to be atomic across cash, position, trade-history, and snapshot; NFR-5 requires durable persistence across restarts. The app has concurrent writers from different sources — the HTTP trade path and the 30s/post-trade snapshot task (and chat-initiated trades) — even though there is one process and one event loop.

**Decision:** We will use SQLite WAL journal mode, a single writer connection serialized behind an asyncio lock, `busy_timeout` set, and `synchronous=NORMAL` (WAL-consistent; optionally `FULL` if a durability regression appears), and we will wrap a trade's four writes (cash + position + trade + snapshot) in one explicit transaction.

**Consequences:**
- **Positive:** readers (SSE-adjacent portfolio reads) don't block the writer; a trade can never be observed half-applied (the single transaction makes NFR-4 mechanical); the bind-mounted file is the durable record across restarts (NFR-5).
- **Negative:** WAL adds a `-wal`/`-shm` sidecar alongside the main file at runtime (both live inside the bind-mounted `db/`, so durability is unaffected, but users copying "the DB file" should copy the directory, not bypass WAL mid-run).
- **Neutral:** single-writer serialization is a non-issue at A6 throughput — it is the correct cost of correctness at single-user scale.

**Alternatives considered:** default rollback journal (writer blocks readers); multiple writer connections (raises `SQLITE_BUSY` / risks interleaved writes); `synchronous=OFF` (faster but can lose committed data on power loss — rejected against NFR-5).

### ADR-013: Blocking SQLite access runs off the event loop via one DB worker thread

**Status:** Accepted
**Date:** 2026-10-10
**Deciders:** solution-architect (proposed for user/caller review)

**Context:** ADR-010 commits to one uvicorn worker/one event loop, and ADR-012 commits to a single lock-guarded writer connection in WAL with `synchronous=NORMAL`. But SQLite calls from Python are blocking: executing a trade's `BEGIN…COMMIT` (or even a read) synchronously on the event loop would stall the SSE stream (NFR-1, ~500ms cadence) and the market-data stepper for the duration of each call. At single-user scale the calls are sub-millisecond, but a `busy_timeout` wait or a page-cache miss can still block, and the rule "no blocking I/O on the loop" must hold regardless of typical timing — otherwise the exact stall ADR-010's "Negative" consequence warns about becomes reachable.

**Decision:** We will confine all SQLite I/O to a single dedicated worker thread owned by `db/`, and expose every DB call as an async function that dispatches the call to that thread via `run_in_threadpool` / `loop.run_in_executor`. The event-loop asyncio lock from ADR-012 remains the writer-serialization gate (one in-flight write at a time). `db/` exposes:
- `init_db()` (async): lazy schema + seed, idempotent, guarded — runs off-loop.
- `query(sql, params)` (async): read path, off-loop; WAL readers may proceed concurrently with the writer.
- `run_in_transaction(fn)` (async): acquires the writer lock, then `BEGIN IMMEDIATE` → `fn(conn)` → `COMMIT` (ROLLBACK on exception) on the worker thread.

This is a **refinement, not a supersession**: single writer connection, WAL, `busy_timeout`, and `synchronous=NORMAL` are all unchanged (ADR-012).

**Consequences:**
- **Positive:** the event loop stays free for SSE ticks, the price stepper, and request handling; trade atomicity (NFR-4) is preserved exactly (one short transaction on the worker thread); concurrent writers are still serialized deterministically.
- **Negative:** adds one background thread (still one process, no networked dependency — NFR-9/NFR-11 intact); every caller must go through the async helpers rather than holding a raw connection (slightly more ceremony); the worker thread is a new failure point the lifespan supervisor must own (a crashed/unresponsive thread is caught at shutdown/trade-timeout, logged, and restarted with the process).
- **Neutral:** at A6 throughput this is far beyond sufficient; the thread is the correct cost of correctness at single-user scale, mirroring ADR-012's wording.

**Alternatives considered:** run SQLite synchronously on the loop (rejected — stalls SSE during writes, contradicts ADR-010's rationale); one thread per call (rejected — reintroduces the concurrent-writer contention ADR-012 removes); `aiosqlite`/async driver (rejected — adds a dependency and a second connection model not in ADR-012).

## 8. Gaps (REQUIRED) — resolved by the owner 2026-10-10 (accepted recommendations as-is)

- **Q1 [PM]** FR-25's errors array and R2 ("LLM message text vs. backend errors may disagree") — RESOLVED (owner 2026-10-10): accept as-is — FR-25's envelope already separates `message` (LLM text, unmodified) from `errors[]` (backend truth); Sprint 8 US-18/US-20 render both without reconciling; no system-prompt constraint on asserted outcomes.
- **Q2 [USER]** LLM cost ceiling (ADR-008 / PRD §11 Open Q) — RESOLVED (owner 2026-10-10): no ceiling for v1 — no per-turn token guard or monthly cap; the single safety timeout stands; cost stays `UNVERIFIED`.
- **Q3 [PM]** The `decimal.Decimal` + `REAL` persistence split (ADR-011) — RESOLVED (owner 2026-10-10): A5 confirmed — "no rounding" = no rounding to cents and no rounding of the avg-cost terms, not arbitrary-precision storage; no schema change.
- **Q4 [USER]** The LLM safety-ceiling value (60s fixed constant vs. configurable) — impact: trivial, low-risk (a constant in `llm/`; user-visible only in that a hung provider returns 502 after 60s instead of 30s or 120s). Options: (a) accept the 60s fixed ceiling as written, (b) shorten to 30s, (c) make it env-configurable `LLM_TIMEOUT_S` with a 60s default. Assumed meanwhile: 60s fixed, per the rule "ceiling, not an SLO" (A3; `TODO(NFR-3-SLO)` stands). RESOLVED (owner 2026-10-10): accept the 60s fixed constant.

No other unresolved `[PM]` questions remain: the PRD fully covers the remaining scope, and A7/A8 stay `UNVERIFIED` only because no live pricing lookups were permitted.