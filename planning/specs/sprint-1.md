# Spec: Sprint 1 — Project Skeleton & Shared Contracts

**Track:** default  **Stories:** US-34, US-35, US-36, US-37, US-38  **Status:** ready
**Sources:** `agent-docs/idea.md` §3-§7, §11; `planning/product-req-document(PRD).md` §6-§7 FR-1, FR-4, FR-5b, FR-30, FR-31, FR-33; `planning/sprint.md` Sprint 1; constitution v1.0.0
**Depends on:** none (foundational sprint)
**Touches:** `backend/**`, `frontend/**` (skeleton only), `Dockerfile`, `db/**`

<!-- Status is "ready" only when section 9 has no open Q or C. -->

## 1. User scenarios

**Primary flow — a developer continuing the build.** A developer (or an engineer subagent in a later sprint) checks out the repo and needs a backend and frontend project structure, a schema, a market-data contract, and a container shape that are already final so that Sprint 2 onward add real logic into fixed slots rather than inventing their own. They run `uv sync` in `backend/`, start the FastAPI app, and confirm `GET /api/health` succeeds. They run `docker build`/`docker run` and confirm the same health check succeeds inside the container, with the SQLite file appearing at the bind-mounted `./db` path on the host. They run `npm run build` in `frontend/` and confirm a static-export artifact is produced. Nothing in this sprint is end-user-facing — there is no watchlist, chart, trade bar, or chat UI yet.

**Alternate flow — fresh database.** On a machine with no existing `db/trade-digital-assistant.db`, the backend creates all six tables and seeds one profile row and ten watchlist rows with no manual migration step, so Sprint 2's SSE stream and Sprint 3's trading engine have real data to read on day one.

**Alternate flow — restart with existing data.** On a machine where the DB file already exists (with real or test data in it), restarting the backend process must not re-seed, overwrite, or duplicate any row.

## 2. Functional requirements

| ID | Requirement | Source |
|---|---|---|
| FR-1.1 | Backend project MUST be managed with `uv` (lockfile + `pyproject.toml`) | ADR-005 |
| FR-1.2 | `GET /api/health` MUST exist and return success while the process is up | PRD FR-33 |
| FR-1.3 | FastAPI app MUST serve all `/api/*` routes from one process on port 8000 | ADR-004 |
| FR-1.4 | Backend MUST lazily create schema and seed default data on missing file/tables, with no migration step | PRD FR-31 |
| FR-1.5 | Schema MUST include all six PRD §7 tables, each with hardcoded `user_id="default"` | PRD §7; NFR-10 |
| FR-1.6 | Lazy-init MUST NOT re-seed/overwrite existing data on repeated startup | PRD FR-31; EC-16 |
| FR-1.7 | System MUST provide one market-data abstraction with two interchangeable implementations, selected by `MASSIVE_API_KEY` | PRD FR-1 |
| FR-1.8 | Interface MUST specify a single shared in-memory price cache (latest/previous price, timestamp per ticker) | PRD FR-5b |
| FR-1.8b | `PriceQuote` MUST carry a `change_direction` field alongside ticker, price, previous price and timestamp | PRD FR-4 |
| FR-1.9 | Both implementations MUST conform to the same interface — no downstream code change on swap | ADR-007 |
| FR-1.10 | Docker skeleton MUST bind-mount `db/` to `/app/db`, not a named volume | PRD FR-30 |
| FR-1.11 | Skeleton MUST run as a single container, single port, no compose-based scale-out | ADR-004 |
| FR-1.12 | Frontend MUST be a Next.js app configured for static export (`output: 'export'`), no SSR/ISR | ADR-002 |
| FR-1.13 | This sprint MUST scaffold frontend project structure/build config only — no feature components ship | New (scoped by this sprint; anchored to ADR-002, no PRD FR number exists) |

**Non-functional requirements**

| ID | Requirement | Source |
|---|---|---|
| NFR-1.2 | This sprint establishes the durability foundation (bind-mounted file structure) only — the full cross-restart guarantee is tested end-to-end in Sprint 10 (US-33) | PRD NFR-5 (foundation only) |
| NFR-1.3 | Schema MUST hardcode `user_id="default"` on every table with no auth/session/multi-tenant scaffolding added | Constitution Principle V; PRD NFR-10 |
| NFR-1.4 | Backend skeleton MUST expose no route beyond `GET /api/health` — no trade/watchlist/portfolio/chat logic, even stubbed, ships this sprint | Constitution Principle I |

**Success criteria:**
- A fresh checkout runs `uv sync` and serves a successful `GET /api/health` with no manual pip/venv step.
- A fresh checkout with no existing `db/trade-digital-assistant.db` ends up, after one backend start, with exactly one profile row and ten watchlist rows, with zero manual database setup.
- Restarting the backend against a `db/` directory that already has data changes nothing in that data.
- `docker build && docker run -v $(pwd)/db:/app/db -p 8000:8000 ...` serves the same health check from a single process, and the resulting SQLite file is visible and openable on the host under `./db/`.
- Sprint 2's simulator and Sprint 4's Massive client can each be implemented against the published market-data interface with zero change to its method signatures or price-cache shape.
- `npm run build` in `frontend/` produces a static-export artifact with no Next.js server process required to serve it.

## 3. Interfaces and data

### 3.1 Backend project layout (US-34)

```
backend/
├── pyproject.toml          # uv project; requires-python = ">=3.12"; deps: fastapi, uvicorn, pydantic
├── uv.lock                 # committed
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI() instance, mounts routers, lifespan hook calls db.init_db()
│   └── api/
│       ├── __init__.py
│       └── health.py        # APIRouter: GET /api/health
├── db/
│   ├── __init__.py
│   ├── connection.py         # DB_PATH resolution, get_connection()
│   ├── schema.py             # DDL in 3.2, init_db()/create_tables()
│   └── seed.py                # seed_defaults()
└── market_data/
    ├── __init__.py            # MarketDataProvider Protocol, PriceQuote
    ├── cache.py                # PriceCache
    └── factory.py              # get_market_data_provider()
```

`D1` DECISION: this exact module layout is an internal engineering choice (greenfield — no prior code to diverge from); the engineer may adjust file names/sub-package boundaries but MUST keep `backend/db/` as the schema/seed home (US-34 AC) and MUST keep the market-data Protocol importable from a single `backend/market_data` package so Sprint 2 and Sprint 4 import the same names — rationale: a stable public import path is what makes the Sprint 2/4 contract enforceable, internal file splitting is not.

`GET /api/health` response: `200 {"status": "ok"}`. `A1` ASSUMPTION: this exact body shape, because PRD FR-33 only requires "a success status" with no body schema specified; if wrong, this is a one-line change to `health.py` and its test.

### 3.2 SQLite schema (US-35) — exact DDL, PRD §7 / idea.md §7

All six tables are created with `CREATE TABLE IF NOT EXISTS`. `DB_PATH` defaults to `db/trade-digital-assistant.db` (relative to the process working directory — `/app` inside the container, matching the `./db:/app/db` bind mount), overridable via a `DB_PATH` environment variable so tests can point at a temp file.

```sql
CREATE TABLE IF NOT EXISTS users_profile (
    id            TEXT PRIMARY KEY,
    cash_balance  REAL NOT NULL DEFAULT 10000.0,
    created_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS watchlist (
    id         TEXT PRIMARY KEY,
    user_id    TEXT NOT NULL DEFAULT 'default',
    ticker     TEXT NOT NULL,
    added_at   TEXT NOT NULL,
    UNIQUE(user_id, ticker)
);

CREATE TABLE IF NOT EXISTS positions (
    id          TEXT PRIMARY KEY,
    user_id     TEXT NOT NULL DEFAULT 'default',
    ticker      TEXT NOT NULL,
    quantity    REAL NOT NULL,
    avg_cost    REAL NOT NULL,
    updated_at  TEXT NOT NULL,
    UNIQUE(user_id, ticker)
);

CREATE TABLE IF NOT EXISTS trades (
    id           TEXT PRIMARY KEY,
    user_id      TEXT NOT NULL DEFAULT 'default',
    ticker       TEXT NOT NULL,
    side         TEXT NOT NULL CHECK (side IN ('buy', 'sell')),
    quantity     REAL NOT NULL,
    price        REAL NOT NULL,
    executed_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS portfolio_snapshots (
    id           TEXT PRIMARY KEY,
    user_id      TEXT NOT NULL DEFAULT 'default',
    total_value  REAL NOT NULL,
    recorded_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS chat_messages (
    id          TEXT PRIMARY KEY,
    user_id     TEXT NOT NULL DEFAULT 'default',
    role        TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content     TEXT NOT NULL,
    actions     TEXT,
    created_at  TEXT NOT NULL
);
```

Notes binding Sprint 3+ to this exact shape:
- `id` columns are UUID strings (`str(uuid4())`), generated application-side — not `AUTOINCREMENT`.
- All `*_at`/`created_at`/`recorded_at`/`executed_at`/`added_at`/`updated_at` columns are ISO-8601 text timestamps, application-generated.
- `positions.quantity` and `avg_cost` are `REAL` to support fractional shares (PRD §7 Trading Rules).
- `chat_messages.actions` is nullable `TEXT` holding inline JSON; `NULL` for user-authored messages (PRD FR-26).
- `watchlist` and `positions` both carry `UNIQUE(user_id, ticker)`; a ticker with no holdings has no `positions` row (deleted, not zeroed, per PRD FR-10 — enforced starting Sprint 3, not this sprint).

### 3.3 Lazy init and seed (US-35)

```python
def init_db(path: str = DB_PATH) -> None:
    """Idempotent. Safe to call multiple times, including concurrently."""
```

`D2` DECISION: `init_db()` is guarded by a process-wide `threading.Lock` (or `asyncio.Lock` if called from an async startup hook) AND is itself idempotent at the SQL level: it opens one connection, creates the parent directory if missing (EC-1.1), runs all six `CREATE TABLE IF NOT EXISTS` statements, then inside a single `BEGIN IMMEDIATE` transaction checks `SELECT COUNT(*) FROM users_profile` — if `0`, inserts the one profile row and the ten watchlist rows, then commits; if `>0`, commits with no further writes. The lock plus the single-transaction count-then-insert makes concurrent calls (near-simultaneous first requests, US-35 AC) resolve to exactly one seed pass — rationale: SQLite's own transaction isolation is not sufficient alone against two processes/threads racing the file-creation step, so the in-process lock closes that gap for the single-process v1 deployment (Constitution Principle V — no multi-process scale-out).

`D3` DECISION: `init_db()` is invoked once from a FastAPI `lifespan` startup hook in `app/main.py`. Backend access to SQLite uses the stdlib `sqlite3` module synchronously (not `aiosqlite`) — acceptable per Constitution Principle V (single-user, no horizontal scaling); Sprint 3 inherits this choice for trade-execution transactions unless it documents a reason to change.

A 0-byte file at `DB_PATH` is treated identically to a missing file (EC-1.5 / FR-1.4): `init_db()` opens it with `sqlite3.connect`, which succeeds on an empty file, and then runs the same `CREATE TABLE IF NOT EXISTS` + count-then-seed logic above.

### 3.4 Market-data interface contract (US-36) — pinned for Sprint 2 and Sprint 4

```python
# backend/market_data/__init__.py
from dataclasses import dataclass
from typing import Literal, Protocol

ChangeDirection = Literal["up", "down", "flat"]

@dataclass(frozen=True)
class PriceQuote:
    ticker: str
    price: float
    previous_price: float
    timestamp: str              # ISO-8601
    change_direction: ChangeDirection

class MarketDataProvider(Protocol):
    async def start(self) -> None:
        """Begin producing prices (background task/poll loop). Called once at app startup."""
        ...

    async def stop(self) -> None:
        """Stop the background task cleanly (used by tests and shutdown)."""
        ...

    def get_price(self, ticker: str) -> PriceQuote | None:
        """Read-only. Returns None if the ticker is not yet tracked/has no quote."""
        ...

    def tracked_tickers(self) -> set[str]:
        ...

    def track(self, ticker: str) -> None:
        """Start tracking an arbitrary ticker string — no hardcoded whitelist."""
        ...

    def untrack(self, ticker: str) -> None:
        ...
```

```python
# backend/market_data/cache.py
class PriceCache:
    """One shared instance per process. Exactly one writer (the active
    MarketDataProvider's background task); any number of readers
    (SSE handlers, REST handlers)."""

    def get(self, ticker: str) -> PriceQuote | None: ...
    def get_all(self) -> dict[str, PriceQuote]: ...
    def set(self, ticker: str, quote: PriceQuote) -> None: ...   # writer-only by convention
    def tickers(self) -> set[str]: ...
```

```python
# backend/market_data/factory.py
import os

def get_market_data_provider() -> "MarketDataProvider":
    """Resolved exactly once at process startup, not re-evaluated per request."""
    key = os.environ.get("MASSIVE_API_KEY", "").strip()
    if key:
        return MassiveMarketDataProvider(...)   # implemented in Sprint 4
    return SimulatorMarketDataProvider(...)      # implemented in Sprint 2
```

This sprint defines the Protocol, the `PriceQuote` shape, the `PriceCache` contract, and the factory's selection rule only. `D4` DECISION: since neither concrete implementation exists yet, `factory.py` this sprint returns a placeholder stub type (e.g., `NotImplementedProvider`, raising `NotImplementedError` only when `start()` is actually called) so the selection logic itself (which type is chosen, based on which env var state) is testable now without inventing simulator/Massive behavior — rationale: the selection rule is this sprint's actual deliverable; the provider bodies are not.

`A3` ASSUMPTION: `MASSIVE_API_KEY` is stripped of surrounding whitespace before the non-empty check, so a whitespace-only value is treated as empty (simulator selected) — because PRD FR-1 says "non-empty value" without addressing whitespace, and treating whitespace-only as "set" would silently select a provider with no usable key; if wrong, remove the `.strip()`.

### 3.5 Docker skeleton (US-37)

```dockerfile
FROM python:3.12-slim

ARG APP_UID=1000
ARG APP_GID=1000

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    PATH="/app/backend/.venv/bin:${PATH}"

WORKDIR /app
RUN pip install --no-cache-dir uv
COPY backend/ /app/backend/
RUN cd /app/backend && uv sync --frozen

RUN groupadd --gid "${APP_GID}" app \
    && useradd --uid "${APP_UID}" --gid "${APP_GID}" --no-create-home \
       --home-dir /nonexistent --shell /usr/sbin/nologin app \
    && mkdir -p /app/db \
    && chown app:app /app/db

USER app:app
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--app-dir", "/app/backend"]
```

Run form: `mkdir -p db && docker run -d -v "$(pwd)/db:/app/db" -p 8000:8000 --env-file .env <image>`. Single-stage, Python-only (FR-1.10/FR-1.11/US-37 AC) — the Node/frontend build stage is explicitly deferred to Sprint 9 (idea.md §11). `DB_PATH` inside the container resolves to `/app/db/trade-digital-assistant.db` (relative `db/...` from `WORKDIR /app`), matching the bind mount.

**Non-root hardening (traces to FR-1.10 and FR-1.11; user-approved 2026-10-14, see D5). The container MUST run the app as an unprivileged user (`app`), never root; `/app/backend` MUST be read-only to that user and `/app/db` the only path the app writes to; the image MUST also run correctly when started with an arbitrary `--user <uid>:<gid>` that owns the bind-mounted `db/`.** The app runs as `app` (uid/gid `APP_UID`/`APP_GID`, default 1000). Code and the venv are installed as root and stay root-owned, so `/app/backend` is read-only to the app user; `/app/db` is the only writable path (also writable with no mount, because it is chowned in the image). `PYTHONDONTWRITEBYTECODE=1` plus build-time `UV_COMPILE_BYTECODE=1` mean nothing writes `.pyc` at runtime. The `CMD` runs `uvicorn` straight from the prebuilt venv on `PATH`: there is no `uv run` at start-up, so nothing is synced and no `HOME`, cache dir or network is needed (the user has `--home-dir /nonexistent`). PID 1 is therefore uvicorn itself.

**Bind-mount ownership by host:**

| Host | What to do | Why |
|---|---|---|
| Docker Desktop (macOS, Windows) | Nothing; no `--user` flag | File sharing maps ownership, so the uid-1000 process can write the bind mount |
| Native Linux, host uid is 1000 | Nothing | Default `APP_UID` matches |
| Native Linux, other uid | `mkdir -p db` as the invoking user, then either `docker run --user "$(id -u):$(id -g)" ...` (works for any uid; the app needs no HOME or other writable path) or `docker build --build-arg APP_UID=$(id -u) --build-arg APP_GID=$(id -g)` | Without it, `db/` is owned by another uid and the container exits at startup with a `DBNotWritableError` naming the path, uids and this remedy (EC-1.9). Also create `db/` before `docker run`: Docker would otherwise create it root-owned |

Verification limits: TC-1.24 to TC-1.28 run against the real image on whatever Docker the developer has. TC-1.29 enforces uid ownership with an ext4 Docker-managed volume to approximate a Linux bind mount; no native-Linux-host run has been performed.

### 3.6 Frontend skeleton (US-38)

```
frontend/
├── package.json          # Node 20 (idea.md §11); npm as package manager
├── next.config.js        # output: 'export'
├── app/
│   ├── layout.tsx          # minimal shell, no feature components
│   └── page.tsx            # placeholder page
└── tsconfig.json
```

`next.config.js`:
```js
/** @type {import('next').NextConfig} */
module.exports = { output: 'export' };
```

`npm run build` produces `frontend/out/` (Next.js's default static-export directory) containing `index.html` and no server bundle. No watchlist/chart/trade-bar/chat component directories are created this sprint (US-38 AC; FR-1.13).

## 4. Acceptance criteria

| ID | Refines | Given / When / Then | Covers |
|---|---|---|---|
| AC-1.1 | US-34/1 | Given a fresh checkout with no virtualenv, when a developer runs `uv sync` inside `backend/`, then dependencies install from the committed `uv.lock` with no manual pip/venv step and the command exits 0 | FR-1.1 |
| AC-1.2 | US-34/2 | Given the backend process is running, when a client sends `GET /api/health`, then the response is `200 {"status": "ok"}` | FR-1.2 |
| AC-1.3 | US-34/3 | Given the backend project, when inspecting its layout, then `backend/pyproject.toml` exists and a `backend/db/` subpackage exists reserved for schema/seed logic | FR-1.1, FR-1.4 |
| AC-1.4 | US-34/4 | Given the backend route table at the end of this sprint, when enumerating registered routes, then only `GET /api/health` exists — no trade/watchlist/portfolio/chat route is registered | FR-1.2, FR-1.3, NFR-1.4 |
| AC-1.5 | US-35/1 | Given no SQLite file exists at `DB_PATH`, when the backend starts, then all six tables (`users_profile`, `watchlist`, `positions`, `trades`, `portfolio_snapshots`, `chat_messages`) are created with no migration step | FR-1.4, FR-1.5 |
| AC-1.6 | US-35/2 | Given a freshly initialized schema, when seeding runs, then exactly one `users_profile` row exists (`id="default"`, `cash_balance=10000.0`) and exactly ten `watchlist` rows exist for AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX | FR-1.5 |
| AC-1.7 | US-35/3 | Given the schema DDL in §3.2, when compared against PRD §7, then column names/types/constraints match exactly, including `UNIQUE(user_id, ticker)` on `watchlist` and `positions`, `REAL` types for fractional/money columns, and `chat_messages.actions` as nullable `TEXT` | FR-1.5, NFR-1.3 |
| AC-1.8 | US-35/4 | Given an existing DB file with user data already present (e.g., a manually inserted trade row), when the backend restarts, then lazy-init does not re-seed, overwrite, or duplicate any existing row | FR-1.6 |
| AC-1.9 | US-35/5 | Given a 0-byte file at `DB_PATH`, when the backend starts, then it is treated as missing and lazy-init runs (schema created, data seeded) | FR-1.4 |
| AC-1.10 | US-35/6 | Given two near-simultaneous calls to `init_db()` racing an uninitialized DB, when both execute concurrently, then exactly one `users_profile` row and ten `watchlist` rows exist afterward, with no unhandled UNIQUE-constraint crash | FR-1.6 |
| AC-1.11 | US-36/1 | Given `MASSIVE_API_KEY` is unset, empty, or whitespace-only, when `get_market_data_provider()` resolves a mode, then it selects the simulator provider type; given it is a non-empty, non-whitespace string, then it selects the Massive provider type | FR-1.7 |
| AC-1.12 | US-36/2 | Given the market-data interface contract, when inspected, then `PriceQuote` defines `ticker`, `price`, `previous_price`, `timestamp`, and `change_direction` fields | FR-1.8, FR-1.8b, FR-1.9 |
| AC-1.13 | US-36/3 | Given the `PriceCache` contract, when inspected, then it defines one cache keyed by ticker with a single writer-facing `set` method and reader methods (`get`, `get_all`) usable by any number of callers | FR-1.8 |
| AC-1.14 | US-36/4 | Given the Sprint 1 codebase, when searching `backend/market_data/**`, then no GBM math, correlated-move logic, or Massive REST polling code exists — only the Protocol/dataclass/cache/factory contract | FR-1.7, FR-1.9 |
| AC-1.15 | US-36/5 | Given the `track`/`get_price` methods, when called with an arbitrary ticker string not in the default ten, then the signature accepts it with no hardcoded whitelist restricting it | FR-1.7 |
| AC-1.16 | US-37/1 | Given a fresh checkout, when running `docker build` then `docker run -p 8000:8000 ...`, then `GET /api/health` on port 8000 returns `200 {"status": "ok"}` | FR-1.2, FR-1.10, FR-1.11 |
| AC-1.17 | US-37/2 | Given the container is run with `-v $(pwd)/db:/app/db`, when the backend lazily initializes the DB, then the resulting SQLite file appears at `./db/trade-digital-assistant.db` on the host, not only inside the image layer | FR-1.10, NFR-1.2 |
| AC-1.18 | US-37/3 | Given the running container, when inspecting listening ports/processes, then exactly one process serves port 8000 and no second frontend container/process exists | FR-1.11 |
| AC-1.19 | US-37/4 | Given the Sprint 1 `Dockerfile`, when inspected, then it is single-stage Python-only with no Node/npm build stage | FR-1.10, FR-1.11 |
| AC-1.20 | US-38/1 | Given the frontend project, when running `npm run build`, then a static-export artifact is produced at `frontend/out/` and `next.config.js` sets `output: 'export'` | FR-1.12 |
| AC-1.21 | US-38/2 | Given the frontend `app/` directory, when inspected, then no watchlist, chart, trade-bar, or chat component exists — only scaffold/layout files | FR-1.13 |
| AC-1.22 | US-38/3 | Given the static-export build output, when served as static files, then no Next.js server/SSR/ISR process is required to render any page | FR-1.12 |
| AC-1.23 | US-37 hardening (user-approved) | Given the built image and a running container, when inspecting the image config and PID 1, then the image `USER` is `app:app`, PID 1 is `uvicorn` (no `uv run` wrapper) and its real and effective uid are `1000` (the `APP_UID` default), never `0` | FR-1.10, FR-1.11 |
| AC-1.24 | US-37 hardening (user-approved) | Given the image run as its default user with no bind mount, when the process tries to create a file in `/app/backend` then it is denied, and when it creates a file in `/app/db` then it succeeds | FR-1.10, FR-1.11 |
| AC-1.25 | US-37 hardening (user-approved) | Given a container run as non-root against a bind-mounted `db/`, when the data is changed, the container is removed entirely and a new container is run against the same `db/`, then the changed data is still present and no row is re-seeded | FR-1.10, FR-1.11, NFR-1.2 |
| AC-1.26 | US-37 hardening (user-approved) | Given a `db/` writable by an arbitrary uid not present in the image (e.g. `4242`), when the container is run with `--user 4242:4242`, then `GET /api/health` returns `200`, `id -u` in the container is `4242`, and the SQLite file is created and seeded in the bind mount | FR-1.10, FR-1.11 |
| AC-1.27 | US-37 hardening (user-approved) | Given an `/app/db` whose owner is a uid different from the container uid, when the container starts, then it exits non-zero without serving (no silent fallback and no root privilege escalation), and when started with `--user` equal to the directory owner it serves `200` and the DB file is owned by that uid | FR-1.10, FR-1.11 |

## 5. Edge cases

| ID | Category | Condition | Expected behaviour | Source |
|---|---|---|---|---|
| EC-1.1 | Boundary / filesystem | `db/` parent directory does not exist on disk when `init_db()` runs | Lazy-init MUST create the directory, then the file; MUST NOT error because the parent is missing | D2 |
| EC-1.2 | Error state | `DB_PATH` file exists, is non-zero size, but is not a valid SQLite file (corrupted) | Startup MUST fail fast with a clear error and MUST NOT attempt to silently wipe/re-create or re-seed the file | Constitution Principle IV |
| EC-1.3 | Concurrency | Two near-simultaneous first requests race the uninitialized DB | Exactly one seed pass executes; no duplicate rows, no unhandled UNIQUE-constraint crash | FR-1.6 (AC-1.10) |
| EC-1.4 | Input boundary | `MASSIVE_API_KEY` is set to a whitespace-only string (e.g., `" "`) | Treated as empty after stripping; simulator provider type selected | A3 |
| EC-1.5 | Boundary | `DB_PATH` file exists and is exactly 0 bytes | Treated as missing; lazy-init runs (schema + seed) | FR-1.4 (AC-1.9) |
| EC-1.6 | Recovery | Container stopped and restarted (via scripts, not `docker rm -v`) against existing bind-mounted data | Lazy-init detects existing tables/rows and performs no reseed | FR-1.6 (AC-1.8) |
| EC-1.7 | System failure | `uv.lock` is missing or stale when `uv sync --frozen` runs (e.g., in `docker build`) | The command MUST fail loudly rather than silently resolving a fresh, uncommitted lock | ADR-005 |
| EC-1.8 | Boundary | A ticker string passed to `track()`/`get_price()` is empty, lowercase, or contains non-alphanumeric characters | Interface signature accepts it (`str` with no validation) — actual accept/reject validation rules are Sprint 4 scope (watchlist add), not this sprint's interface contract | FR-1.7 (out of scope boundary — see §8) |
| EC-1.9 | Environment | Linux host: bind-mounted `db/` is owned by a uid other than the container uid (default 1000) | Container fails fast at startup (`init_db()` cannot open the file; non-zero exit) rather than serving or running as root. Remedy is documented in §3.5: build with `APP_UID`/`APP_GID` set to the host ids, or run with `--user "$(id -u):$(id -g)"`. Docker Desktop (macOS/Windows) maps bind-mount ownership and needs neither. `init_db()` checks the DB directory/file up front and raises `DBNotWritableError`, whose message names the DB path, the process uid/gid, the directory owner uid/gid and the remedy (`--user "$(id -u):$(id -g)"` or `APP_UID`/`APP_GID`); there is no fallback, chmod or behaviour change when the DB is writable (`backend/tests/test_db_init_permissions.py`) | FR-1.10, FR-1.11 |

## 6. Test cases

| ID | Type | File | Input / steps | Expected | Covers |
|---|---|---|---|---|---|
| TC-1.1 | unit | `backend/tests/test_project_skeleton.py` | Read `backend/pyproject.toml` and confirm it declares `fastapi`, `uvicorn`; confirm `backend/uv.lock` exists | Both assertions pass | FR-1.1, AC-1.1, AC-1.3 |
| TC-1.2 | unit | `backend/tests/test_health.py` | `GET /api/health` via FastAPI `TestClient` | `200`, body `{"status": "ok"}` | FR-1.2, AC-1.2 |
| TC-1.3 | unit | `backend/tests/test_health.py` | Enumerate `app.routes`, collect path strings | Exactly `["/api/health"]` (plus framework-internal routes like `/openapi.json`, `/docs`) — no `/api/portfolio`, `/api/watchlist`, `/api/chat`, `/api/stream/*` | FR-1.3, NFR-1.4, AC-1.4 |
| TC-1.4 | unit | `backend/tests/test_db_schema.py` | Call `init_db(path=tmp_path/"test.db")` against a fresh temp path, then query `SELECT name FROM sqlite_master WHERE type='table'` | Result set is exactly `{users_profile, watchlist, positions, trades, portfolio_snapshots, chat_messages}` | FR-1.4, FR-1.5, AC-1.5 |
| TC-1.5 | unit | `backend/tests/test_db_schema.py` | Inspect each table's `PRAGMA table_info` after `init_db()` | Column names/types/constraints match §3.2 exactly (incl. `UNIQUE(user_id, ticker)` on `watchlist`/`positions`) | FR-1.5, AC-1.7 |
| TC-1.6 | unit | `backend/tests/test_db_seed.py` | Call `init_db()` on an empty temp DB, then `SELECT * FROM users_profile` and `SELECT ticker FROM watchlist` | 1 row (`id="default"`, `cash_balance=10000.0`); 10 rows matching `{AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX}` | FR-1.5, AC-1.6 |
| TC-1.7 | unit | `backend/tests/test_db_seed.py` | Call `init_db()` twice in sequence against the same temp path (simulating a restart) | After the 2nd call, still exactly 1 profile row and 10 watchlist rows — no duplicates, no overwrite of a manually-modified `cash_balance` set between calls | FR-1.6, AC-1.8 |
| TC-1.8 | unit | `backend/tests/test_db_seed.py` | Write a 0-byte file at the temp path, then call `init_db()` on it | Schema created, seed rows inserted exactly as TC-1.6 | FR-1.4, AC-1.9, EC-1.5 |
| TC-1.9 | unit | `backend/tests/test_db_init_concurrency.py` | Spawn N (e.g., 8) threads each calling `init_db()` against the same fresh temp path simultaneously | After all threads join: exactly 1 profile row, 10 watchlist rows; no unhandled exception propagated | FR-1.6, AC-1.10, EC-1.3 |
| TC-1.10 | unit | `backend/tests/test_db_init_filesystem.py` | Call `init_db()` with a path whose parent directory does not exist | Directory created; file created; no error | EC-1.1 |
| TC-1.11 | unit | `backend/tests/test_db_init_corruption.py` | Write 20 arbitrary non-SQLite bytes to the temp path, then call `init_db()` | A `sqlite3.DatabaseError` (or an explicit wrapping exception) is raised; the file is left unmodified (not silently re-created) | EC-1.2 |
| TC-1.12 | unit | `backend/tests/test_market_data_factory.py` | Unset `MASSIVE_API_KEY`, call `get_market_data_provider()` | Returns an instance of the simulator provider type | FR-1.7, AC-1.11 |
| TC-1.13 | unit | `backend/tests/test_market_data_factory.py` | Set `MASSIVE_API_KEY="abc123"`, call `get_market_data_provider()` | Returns an instance of the Massive provider type | FR-1.7, AC-1.11 |
| TC-1.14 | unit | `backend/tests/test_market_data_factory.py` | Set `MASSIVE_API_KEY=" "` (single space), call `get_market_data_provider()` | Returns an instance of the simulator provider type | A3, AC-1.11, EC-1.4 |
| TC-1.15 | unit | `backend/tests/test_market_data_contract.py` | Construct `PriceQuote(ticker="AAPL", price=190.0, previous_price=189.5, timestamp="2026-01-01T00:00:00Z", change_direction="up")` | Instance constructs with all 5 fields readable, frozen (immutable) | FR-1.8, FR-1.8b, FR-1.9, AC-1.12 |
| TC-1.16 | unit | `backend/tests/test_market_data_contract.py` | `PriceCache().set("AAPL", quote)` then `.get("AAPL")` | Returns the identical `quote`; `.get("MSFT")` on an untouched cache returns `None` | FR-1.8, AC-1.13 |
| TC-1.17 | unit | `backend/tests/test_market_data_contract.py` | Call `provider.track("ZZZZ-nonstandard")` (an arbitrary, non-default ticker) on a `MarketDataProvider` conformant stub | Call succeeds without raising, ticker appears in `tracked_tickers()` | FR-1.7, AC-1.15, EC-1.8 |
| TC-1.18 | integration | `backend/tests/test_docker_skeleton.py` (marked slow/requires Docker) | Shell: `docker build -t tda-sprint1-skeleton .`; `docker run -d -p 127.0.0.1::8000 -v <tmp>/db:/app/db tda-sprint1-skeleton` (ephemeral host port, read back with `docker port`); `GET /api/health` on that port; inspect `<tmp>/db/` on host; stop container | Build exits 0; health check returns `200`; `trade-digital-assistant.db` exists under the host `<tmp>/db/` directory, not only inside the image; exactly one `uvicorn` process | FR-1.10, FR-1.11, AC-1.16, AC-1.17, AC-1.18, AC-1.19 |
| TC-1.19 | integration | `frontend/package.json` build script (verified by review/CI, no dedicated frontend test framework exists yet this sprint) | Run `npm run build` in `frontend/` | Exit 0; `frontend/out/index.html` exists; no server process started to view it | FR-1.12, AC-1.20, AC-1.22 |
| TC-1.20 | integration | `frontend/` directory listing (verified by review/CI) | `find frontend/app frontend/components -type f 2>/dev/null` (or equivalent) after scaffolding | No file matching `*watchlist*`, `*chart*`, `*tradebar*`, `*trade-bar*`, `*chat*` exists; only layout/scaffold files are present | FR-1.13, AC-1.21 |
| TC-1.21 | unit | `backend/tests/test_market_data_contract.py` | `grep -riE "gbm|geometric|brownian|correlat|massive.*poll|requests\\.get|httpx\\." backend/market_data/` | No match — contract-only code, no simulator math or Massive REST call exists | FR-1.9, AC-1.14 |
| TC-1.22 | integration | `backend/tests/test_docker_skeleton.py` (same slow/Docker-marked suite as TC-1.18) | Stop the TC-1.18 container (via `docker stop`, not `docker rm -v`), then start it again against the same host `<tmp>/db` directory; `GET /api/health` on the published port; query the seeded tables via the DB file directly | Health check succeeds again; `users_profile`/`watchlist` row counts are unchanged from the first run (still 1 and 10) — no reseed on restart | FR-1.6, EC-1.6 |
| TC-1.23 | integration | CI/build script review (`backend/tests/test_project_skeleton.py` asserts on `uv.lock` presence; the frozen-lock failure itself is exercised manually/in CI, not unit-tested) | Delete or stale `backend/uv.lock`, then run `uv sync --frozen` (or the equivalent step inside `docker build`) | Command exits non-zero with an explicit lock-mismatch error, not a silent fresh resolve | EC-1.7 |
| TC-1.24 | integration | `backend/tests/test_docker_skeleton.py` (same slow/Docker-marked suite) | `docker image inspect -f '{{.Config.User}}'`; run the container; `docker exec <c> cat /proc/1/cmdline` and `/proc/1/status` (`Uid:` line) | Image user is `app:app`; PID 1 command contains `uvicorn`; real and effective uid are `1000`, not `0` | FR-1.10, FR-1.11, AC-1.23 |
| TC-1.25 | integration | `backend/tests/test_docker_skeleton.py` | `docker run --rm --entrypoint sh <image> -c 'touch /app/backend/probe'` (expect failure); same with `touch /app/db/probe && rm /app/db/probe` (no mount) | First exits non-zero with a permission-denied/read-only message; second exits 0 | FR-1.10, FR-1.11, AC-1.24 |
| TC-1.26 | integration | `backend/tests/test_docker_skeleton.py` | Start, stop, set `users_profile.cash_balance = 4321.5` on the host file, `docker rm -f` the container, run a new container on the same `<tmp>/db`, health, stop, re-read the file | `cash_balance` is still `4321.5`; counts still 1 profile / 10 watchlist | FR-1.10, FR-1.11, AC-1.25 |
| TC-1.27 | integration | `backend/tests/test_docker_skeleton.py` | `<tmp>/db` made world-writable; `docker run --user 4242:4242 -v <tmp>/db:/app/db`; health; `docker exec <c> id -u` | Health `200`; uid `4242`; DB file exists on host with 1 profile / 10 watchlist rows | FR-1.10, FR-1.11, AC-1.26 |
| TC-1.28 | unit | `backend/tests/test_docker_skeleton.py` (static, needs no Docker) | Parse `Dockerfile`: `ARG APP_UID=1000`, `ARG APP_GID=1000`, `USER app:app` placed after `uv sync --frozen` and before `CMD`, `PYTHONDONTWRITEBYTECODE=1`, `CMD` is a JSON argv starting with `uvicorn` (no `uv run`); exactly one `FROM`, no Node | Every assertion holds | FR-1.10, FR-1.11, AC-1.19, AC-1.23 |
| TC-1.29 | integration | `backend/tests/test_docker_skeleton.py` | Create a throwaway Docker-managed volume (ext4 in the Docker VM, so uid ownership is enforced), add a file so Docker does not copy-up the image's `/app/db` ownership, `chown 2000:2000` it; run the default-user container on it; then run with `--user 2000:2000` | Default-user run exits non-zero with the `DBNotWritableError` message (DB path, `uid=1000 gid=1000`, `owner uid=2000 gid=2000`, `--user`/`APP_UID`/`APP_GID` remedy); `--user 2000:2000` serves `200` and the DB file is owned `2000:2000`. APPROXIMATION of a native Linux bind mount (a volume, not a bind); it does not prove native-Linux behaviour | FR-1.10, FR-1.11, AC-1.27, EC-1.9 |

## 7. Constitution and non-functional checks

| Principle / NFR | How this sprint meets it | Verified by |
|---|---|---|
| I. Fixed v1 Scope, No Silent Expansion | Only the five sprint-plan stories ship; no trade/watchlist/portfolio/chat route or logic exists beyond `/api/health` | TC-1.3 / AC-1.4 |
| II. One Shared Validation Path | Not applicable this sprint — no validation path exists yet; the shared function is built in Sprint 3 (US-8) | review check (deferred) |
| III. Simulated Money, Honest Framing | Not applicable this sprint — no UI exists yet; the disclaimer ships in Sprint 6 (US-16b) | review check (deferred) |
| IV. Data Integrity Over Features | Lazy-init never silently wipes/re-seeds existing or corrupted data (EC-1.2, EC-1.6); bind-mounted file structure is the durability foundation Sprint 3+/Sprint 10 build atomic commits on top of | TC-1.7 / TC-1.11 / AC-1.17 |
| V. Single-User Simplicity by Design | Schema hardcodes `user_id="default"` on every table; no auth/session/multi-tenant scaffolding is added | TC-1.5 / AC-1.4 (no extra routes) |
| VI. Test-Gated Delivery | pytest coverage exists for the health route and every lazy-init/seed/no-reseed/concurrency/corruption path this sprint touches | TC-1.1 through TC-1.17 |
| VII. Process Fit for a Solo Build | No velocity/analytics tracking or multi-reviewer gate introduced by this spec | review check |
| NFR-5 (durability, foundation only per NFR-1.2) | Bind mount verified to put the SQLite file on the host filesystem; full cross-restart guarantee deferred to Sprint 10 US-33 | TC-1.18 / AC-1.17 |
| I. Fixed v1 Scope — non-root hardening (traces to FR-1.10, FR-1.11) | Not in the PRD; added by explicit user decision 2026-10-14 (D5), so the Principle I scope question is resolved, not silently expanded. Adds no auth, no multi-tenancy (Principle V unaffected) | TC-1.24 to TC-1.29 / AC-1.23 to AC-1.27 |

## 8. Out of scope

- GBM price simulation, per-ticker drift/volatility, correlated sector moves, event jumps (Sprint 2)
- Massive REST polling/response parsing, tier-governed poll interval (Sprint 4)
- `GET /api/stream/prices` SSE endpoint (Sprint 2)
- Trade execution/validation logic, `POST /api/portfolio/trade`, average-cost recalculation, atomic commit (Sprint 3)
- `POST /api/watchlist`, `DELETE /api/watchlist/{ticker}` routes and their mode-dependent validation (Sprint 4)
- Any frontend feature component — watchlist panel, chart, heatmap, positions table, trade bar, chat panel, disclaimer (Sprints 5-8)
- LLM/chat integration, `POST /api/chat`, `GET /api/chat`, `LLM_MOCK` mode (Sprint 7)
- Multi-stage Docker build (Node build stage), start/stop scripts, including their `--user` handling and creating `db/` before `docker run` (Sprint 9, FR-9.2, FR-9.3)
- Full Playwright/E2E suite, container-restart durability proof (Sprint 10)
- Authentication, multi-tenancy, horizontal scaling (v2 — PRD §9 Out of Scope; Constitution Principle V)
- Actual ticker-string validation rules (what makes a ticker acceptable/rejected) — the interface merely accepts arbitrary strings this sprint; validation logic is Sprint 4 (EC-1.8)

## 9. Open items

- **A1** ASSUMPTION `GET /api/health` returns `200 {"status": "ok"}` — because PRD FR-33 specifies only "a success status" with no body schema; if wrong: change is isolated to `health.py` and `TC-1.2`.
- **A3** ASSUMPTION `MASSIVE_API_KEY` is whitespace-stripped before the empty check, so a whitespace-only value selects the simulator — because PRD FR-1 says "non-empty value" without addressing whitespace, and the alternative (treating whitespace as "set") would silently select a provider with no usable key; if wrong: remove the `.strip()` call in `factory.py` and update `TC-1.14`/`EC-1.4`.
- **D1** DECISION Exact backend module layout (`app/`, `db/`, `market_data/` sub-packages) — internal engineering choice on a greenfield codebase; constrained only by keeping `backend/db/` and a single importable `backend/market_data` package per the sprint-plan ACs.
- **D2** DECISION `init_db()` idempotency/concurrency guard: in-process lock + single-transaction count-then-seed — chosen because SQLite's own transaction isolation alone doesn't close the race between two threads/requests both finding a missing file before either has created it.
- **D3** DECISION Synchronous stdlib `sqlite3` access via a FastAPI `lifespan` startup hook, not `aiosqlite` — acceptable under Constitution Principle V (no horizontal scaling); Sprint 3 should document a reason before deviating.
- **D4** DECISION `factory.py` returns a placeholder `NotImplementedProvider` stub type this sprint (raising only on `start()`), since no concrete simulator/Massive implementation exists yet — isolates the selection-rule contract (this sprint's deliverable) from the provider bodies (Sprint 2/4's deliverables).
- **D5** DECISION (user, 2026-10-14) The container runs as non-root user `app` (build args `APP_UID`/`APP_GID`, default 1000) with a direct `uvicorn` `CMD`; recorded as user-approved v1 hardening (traces to FR-1.10 and FR-1.11), which resolves the Constitution Principle I scope question. No PRD requirement exists for it and no PRD FR number is claimed and no new Sprint FR number is introduced. Rationale: a compromised or buggy process cannot modify code or write outside `/app/db`. Native-Linux bind-mount ownership is handled by `--user` or build args (§3.5, EC-1.9); Sprint 9 scripts apply it (FR-9.2, FR-9.3).

## 10. Coverage

`python3 .claude/agents/technical-product-manager/skills/tracing-spec-coverage/scripts/check_spec.py planning/specs/sprint-1.md --plan planning/sprint.md --sprint 1` → `OK`
