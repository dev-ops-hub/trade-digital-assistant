# Spec: Sprint 2 — Market Simulator & SSE Streaming

**Track:** default  **Stories:** US-1, US-2, US-5  **Status:** ready
**Sources:** `agent-docs/idea.md` §6; `planning/product-req-document(PRD).md` §6 (FR-1, FR-2, FR-3, FR-4, FR-5b), §7 (NFR-1, NFR-7), §9 (EC-9, EC-11); `planning/sprint.md` Sprint 2; constitution v1.0.0
**Depends on:** Sprint 1 (US-35 seed data: ten default watchlist tickers; US-36 market-data interface contract — `MarketDataProvider` Protocol, `PriceQuote` frozen dataclass, `PriceCache` one-writer/many-readers contract, `get_market_data_provider()` factory)
**Touches:** `backend/market_data/simulator/**`, `backend/stream/**`, `backend/market_data/cache.py` (Sprint 1's `PriceCache`, read/write usage only — no contract changes), `backend/market_data/factory.py` (wiring the no-key branch to the real `SimulatorMarketDataProvider`, replacing Sprint 1's `NotImplementedProvider` stub for that branch only), `app/main.py` (lifespan: construct the shared `PriceCache`, resolve the provider via the factory, call `provider.start()`, expose both to the SSE routes)

<!-- Status is "ready" only when section 9 has no open Q or C. -->

## 1. User scenarios

**Primary flow (US-1/US-2 — the trader, live prices out of the box).** The trader clones the repo and starts the backend with no `MASSIVE_API_KEY` set. At startup the market-data factory (Sprint 1's `get_market_data_provider()`) selects the simulator implementation once, with no external API call attempted. The simulator immediately holds an initial price for each of the ten default watchlist tickers (seeded by Sprint 1's lazy-init) and begins stepping every tracked ticker's price forward on a geometric Brownian motion (GBM) model, using per-ticker drift/volatility, sector-correlated moves, and occasional 2-5% event jumps, at roughly 500ms intervals. The app feels alive the moment it starts, with no manual setup.

**Primary flow (US-5 — the trader, live watchlist via SSE).** The trader's browser (built in Sprint 5) opens a native `EventSource` connection to `GET /api/stream/prices`. The backend holds the connection open and, roughly every 500ms, pushes the current ticker/price/previous-price/timestamp/change-direction for every tracked ticker, read from the one shared `PriceCache` that the simulator's background loop writes to. If the trader opens the app in two browser tabs, both receive the same stream from the same cache — the simulator computes each cycle once regardless of client count. The connection does not get closed by the server, so if the trader's network blips, the browser's native reconnection logic (not custom client code) is what recovers it.

**Alternate flow — the trader, out-of-the-box without an API key.** The trader runs the app with no `MASSIVE_API_KEY` in the environment (unset or empty string). The factory selects the simulator at startup, once, and that choice does not change per request even if an environment variable were edited later in the same process lifetime.

**Alternate flow — ticker held as a position but removed from the watchlist.** PRD EC-11 names this case (streaming must keep covering a position-only ticker); this sprint's SSE scope is explicitly watchlist tickers only, revisited once Sprint 3's portfolio/positions exist and Sprint 4's watchlist removal exists (see §8).

## 2. Functional requirements

| ID | Requirement | Source |
|---|---|---|
| FR-2.1 | In simulator mode, the system MUST generate prices via GBM with per-ticker drift/volatility parameters, each ticker stepped independently from its own parameters | PRD FR-2; S2-US-1/2 |
| FR-2.16 | The simulator MUST NOT ever write a non-positive price to the cache; a GBM/jump step that would produce a non-positive result MUST be floored/clamped before being written | S2-US-1/6 (no PRD-specified exact rule — see D2) |
| FR-2.2 | The simulator MUST apply correlated moves via sector grouping: tech (AAPL, GOOGL, MSFT, AMZN, META, NVDA) and finance (JPM, V) tickers are biased to move together within their group; auto (TSLA) and media (NFLX) are singleton groups with no cross-ticker correlation applied | PRD FR-2; user decision 2026-10-09; S2-US-1/3 |
| FR-2.3 | The simulator MUST update the shared price cache at ~500ms intervals for every tracked ticker | PRD FR-2; S2-US-1/5 |
| FR-2.4 | The simulator MUST generate occasional 2-5% event jumps per ticker, distinguishable from normal GBM step noise | PRD FR-2; S2-US-1/4 |
| FR-2.5 | `get_market_data_provider()` (Sprint 1's factory) MUST select the simulator implementation when `MASSIVE_API_KEY` is unset or an empty/whitespace-only string | PRD FR-1; S2-US-2/1 |
| FR-2.6 | Provider mode selection MUST happen exactly once, at process startup, and MUST NOT be re-evaluated per request | PRD FR-1; S2-US-2/3 |
| FR-2.7 | On startup in simulator mode, the system MUST hold an initial price for each of the ten default watchlist tickers (seeded by Sprint 1's lazy-init), with no manual migration step | PRD FR-31 (foundation); S2-US-1/1, S2-US-2/2 |
| FR-2.8 | `SimulatorMarketDataProvider` MUST implement all six of Sprint 1's `MarketDataProvider` Protocol methods literally (`start`, `stop`, `get_price`, `tracked_tickers`, `track`, `untrack`) — not a different method set or a parallel polling/callback API | ADR-007; US-36 Protocol contract |
| FR-2.9 | All GBM price-step computation, correlated-move application, and event-jump generation MUST occur inside `start()`'s background async loop; no separate parallel task, thread, or mechanism performs price generation | US-36 Protocol contract (one background task per provider); dispatch instruction (avoids repeating Sprint 4's round-1 Protocol-non-conformance defect) |
| FR-2.10 | `GET /api/stream/prices` MUST be a long-lived SSE endpoint that pushes ticker, price, previous price, timestamp, and change-direction for every tracked ticker via native `EventSource` | PRD FR-4; S2-US-5/1 |
| FR-2.11 | The SSE endpoint MUST read from the one shared `PriceCache` instance that the active provider's background loop writes to; it MUST NOT compute or maintain its own second copy of price state | PRD FR-5b; S2-US-5/2 |
| FR-2.12 | The SSE endpoint MUST serve any number of simultaneous connected clients from the same cache read, with the simulator computing each cycle once regardless of client count | PRD FR-5b; S2-US-5/2 |
| FR-2.13 | The SSE endpoint MUST push updates at ~500ms cadence | PRD FR-4, NFR-1; S2-US-5/3 |
| FR-2.14 | The server MUST NOT unilaterally close a long-lived SSE connection; it stays open so native `EventSource` reconnection (not custom client code) is what recovers a dropped connection | PRD NFR-7; S2-US-5/4 |
| FR-2.15 | For Sprint 2, the SSE endpoint's tracked-ticker set MUST be scoped to the current watchlist tickers only; position-held-but-watchlist-removed tickers (PRD EC-11) MUST remain out of scope until Sprint 3 (positions) and Sprint 4 (watchlist removal) exist | PRD EC-11; S2-US-5/5 (sprint-file note) |

**Non-functional requirements**

| ID | Requirement | Source |
|---|---|---|
| NFR-2.1 | Price generation and cache updates occur at ~500ms cadence (qualitative tolerance — no numeric band specified) | PRD NFR-1; S2-US-1/5 |
| NFR-2.2 | The cache MUST never hold a non-positive price for any tracked ticker, at any point observable by a reader | PRD §7 Trading Rules (implied — a non-positive price cannot be a valid trade-fill price); S2-US-1/6 |
| NFR-2.3 | SSE pushes occur at ~500ms cadence | PRD NFR-1; S2-US-5/3 |
| NFR-2.4 | The design relies on native `EventSource` reconnection; no custom client-side reconnect logic is implemented in this sprint's backend contract | PRD NFR-7; S2-US-5/4 |

**Success criteria:**
- Starting the backend with no `MASSIVE_API_KEY` produces live, continuously-changing prices for all ten default tickers within one ~500ms cycle of startup, with zero external network calls attempted.
- Two simultaneous SSE clients observe the identical price sequence for a given ticker at a given moment (same cache, computed once).
- No ticker's price is ever observed at zero or negative, across an extended run (e.g., thousands of cycles).
- A simulated network interruption to an SSE client recovers automatically via the browser's own `EventSource` retry, with no backend-initiated connection close.

## 3. Interfaces and data

### 3.1 Sector groups and per-ticker parameters — `backend/market_data/simulator/params.py`

```python
SECTOR_GROUPS: dict[str, frozenset[str]] = {
    "tech":    frozenset({"AAPL", "GOOGL", "MSFT", "AMZN", "META", "NVDA"}),
    "finance": frozenset({"JPM", "V"}),
    "auto":    frozenset({"TSLA"}),
    "media":   frozenset({"NFLX"}),
}

@dataclass(frozen=True)
class TickerParams:
    seed_price: float
    drift: float        # annualized mu
    volatility: float    # annualized sigma

DEFAULT_PARAMS: dict[str, TickerParams] = {
    "AAPL": TickerParams(seed_price=190.0, drift=0.08, volatility=0.25),
    "GOOGL": TickerParams(seed_price=165.0, drift=0.08, volatility=0.26),
    "MSFT": TickerParams(seed_price=420.0, drift=0.08, volatility=0.22),
    "AMZN": TickerParams(seed_price=180.0, drift=0.10, volatility=0.30),
    "META": TickerParams(seed_price=490.0, drift=0.10, volatility=0.32),
    "NVDA": TickerParams(seed_price=120.0, drift=0.15, volatility=0.45),
    "JPM": TickerParams(seed_price=200.0, drift=0.06, volatility=0.20),
    "V": TickerParams(seed_price=280.0, drift=0.06, volatility=0.18),
    "TSLA": TickerParams(seed_price=250.0, drift=0.05, volatility=0.55),
    "NFLX": TickerParams(seed_price=650.0, drift=0.09, volatility=0.35),
}
```

`D1` DECISION: the exact seed price/drift/volatility values above are an internal engineering choice (idea.md §6 only says "configurable drift and volatility per ticker" and a "curated seed price" with no exact numbers) — any plausible, visually distinguishable set is acceptable; the engineer may adjust the numbers but MUST keep each of the ten default tickers present with a positive seed price and a distinct volatility ordering (TSLA/NVDA most volatile, JPM/V least, matching idea.md's "practice feels real" intent) — rationale: the sprint plan and PRD never pin exact GBM constants, only their existence and shape.

### 3.2 GBM step and sector correlation — `backend/market_data/simulator/engine.py`

```python
def step_price(
    current_price: float,
    params: TickerParams,
    dt: float,                 # time step in years, e.g. 0.5s cadence annualized
    sector_shock: float,       # one shared standard-normal draw per sector per cycle
    idiosyncratic_shock: float,  # one standard-normal draw per ticker per cycle
    correlation: float = 0.6,    # D3
) -> float:
    """
    z = sqrt(correlation) * sector_shock + sqrt(1 - correlation) * idiosyncratic_shock
    raw = current_price * exp(
        (params.drift - 0.5 * params.volatility**2) * dt
        + params.volatility * sqrt(dt) * z
    )
    return max(raw, PRICE_FLOOR)   # FR-2.16 / NFR-2.2
    """

PRICE_FLOOR: float = 0.01  # D2

def maybe_event_jump(price: float, jump_probability: float = 0.02) -> float:
    """
    Each cycle, independently per ticker, with probability `jump_probability`
    (D4) apply a jump of magnitude drawn uniformly from [0.02, 0.05] (2-5%,
    FR-2.4), sign chosen 50/50 up/down, then floor at PRICE_FLOOR.
    """
```

`D2` DECISION: `PRICE_FLOOR = 0.01` (one cent) as the clamp value — the sprint plan explicitly says "no PRD-specified exact rule," only that the result must never be non-positive; one cent is the smallest unit matching the schema's `REAL` price columns elsewhere in the system (Sprint 1 §3.2) — rationale: any positive floor satisfies FR-2.16, this is the smallest sensible one.

`D3` DECISION: a fixed `correlation = 0.6` (shared sector-factor weight) is an internal engineering choice — the PRD/sprint plan name "biased to move together" with no numeric target; 0.6 produces a visually noticeable but not perfectly lock-step correlation. Auto (TSLA) and media (NFLX) are singleton groups, so each draws its own "sector" shock from a group of size one, which is mathematically equivalent to no correlation effect (its `sector_shock` only ever correlates with itself) — rationale: this reuses one formula for all four groups without a special-cased branch for singletons.

`D4` DECISION: `jump_probability = 0.02` per ticker per ~500ms cycle (roughly one jump every 25s per ticker on average) is an internal engineering choice — the sprint plan specifies the jump magnitude (2-5%) and that jumps must be "distinguishable from normal GBM noise," but not their frequency; this rate is clearly separable from the GBM step's typical per-cycle move at the chosen volatilities — rationale: testable via TC-2.5's statistical check without being so frequent that FR-2.1 (per-ticker drift/volatility) and FR-2.4 (jumps) become indistinguishable in a short test window.

### 3.3 `SimulatorMarketDataProvider` — `backend/market_data/simulator/provider.py`

Implements Sprint 1's `MarketDataProvider` Protocol (`planning/specs/sprint-1.md` §3.4) literally — the same six methods, same signatures, no additions to the public contract.

```python
class SimulatorMarketDataProvider:  # implements US-36's MarketDataProvider Protocol
    def __init__(self, cache: PriceCache, tickers: set[str] | None = None) -> None:
        """`tickers` defaults to DEFAULT_PARAMS.keys() (the ten default tickers,
        matching Sprint 1's seeded watchlist). Each tracked ticker's current
        price is initialized to its DEFAULT_PARAMS.seed_price (or, for a
        ticker added later via track() with no curated params, a random seed
        in [50, 300] per D5) and immediately written into `cache` so a
        get_price()/cache read before the first loop tick still returns a
        valid PriceQuote (FR-2.7)."""

    async def start(self) -> None:
        """Called once at app startup (Protocol contract). Spawns one
        background asyncio task running a loop that, every ~500ms
        (asyncio.sleep(0.5)):
          1. For each sector in SECTOR_GROUPS (restricted to tracked tickers
             in that sector), draws one `sector_shock` standard-normal value.
          2. For each tracked ticker: draws its `idiosyncratic_shock`, calls
             step_price() (engine.py) using its TickerParams and that cycle's
             sector_shock, then maybe_event_jump() on the result (FR-2.1,
             FR-2.2, FR-2.4, FR-2.9 — all computation lives inside this loop,
             no separate task).
          3. Builds a PriceQuote(ticker, price=new_price,
             previous_price=<price before this cycle>, timestamp=now (ISO-8601),
             change_direction="up"/"down"/"flat" derived from new vs previous)
             and writes it via cache.set(ticker, quote) (FR-2.3).
        The task is stored on self so stop() can cancel it."""

    async def stop(self) -> None:
        """Cancels and awaits the background loop task cleanly (used by tests
        and shutdown). Idempotent: calling stop() when no task is running
        (start() never called, or stop() already called) does not raise."""

    def get_price(self, ticker: str) -> PriceQuote | None:
        """Read-only passthrough to `cache.get(ticker)`, per the Protocol —
        no simulator-internal state is read directly."""

    def tracked_tickers(self) -> set[str]:
        """Returns the current set of tickers this provider steps each
        cycle."""

    def track(self, ticker: str) -> None:
        """Adds `ticker` to the tracked set (US-36 AC: accepts arbitrary
        ticker strings, no hardcoded whitelist). If `ticker` has no entry in
        DEFAULT_PARAMS, it is assigned a random seed price in [50, 300] and
        default drift/volatility (D5) and placed in no sector group (treated
        as its own singleton for correlation purposes, per D3's formula).
        The ticker's initial price is written to `cache` immediately so a
        read before the next loop tick does not return None."""

    def untrack(self, ticker: str) -> None:
        """Removes `ticker` from the tracked set unconditionally; the next
        loop cycle stops stepping it. Does not remove its last-written entry
        from `cache` (the cache contract, US-36, does not require eviction;
        the ticker simply stops being updated). Performs no position check
        of its own — identical division of responsibility to Sprint 4's
        MassiveMarketDataProvider.untrack (planning/specs/sprint-4.md §3):
        the caller (watchlist service, Sprint 4) is responsible for deciding
        whether untrack() should be called at all."""
```

`D5` DECISION: a ticker tracked via `track()` with no `DEFAULT_PARAMS` entry gets a random seed price in `[50, 300]` and a default `TickerParams(drift=0.08, volatility=0.30)` — this mirrors PRD FR-2 (idea.md §6: "assigned a random seed price in the $50-300 range and default GBM params" for an uncurated ticker) and is the behavior Sprint 4's `add_ticker`/FR-4.7 depends on already existing in this provider; it is in-scope for this sprint because it lives entirely inside `backend/market_data/simulator/**` (this sprint's `**Touches:**`), not Sprint 4's `backend/watchlist/**`.

### 3.4 `PriceCache` usage

Reuses Sprint 1's `PriceCache` contract (`planning/specs/sprint-1.md` §3.4) exactly: `get(ticker)`, `get_all()`, `set(ticker, quote)` (writer-only by convention — the simulator's background loop is the sole writer), `tickers()`. This sprint instantiates one process-wide `PriceCache` and passes it into both the `SimulatorMarketDataProvider` (writer) and the SSE route handlers (reader) — no second cache instance is created.

### 3.5 SSE endpoint — `backend/stream/routes.py`

```python
# GET /api/stream/prices
# Content-Type: text/event-stream

async def stream_prices(request: Request) -> StreamingResponse:
    """
    On connect, enters a loop (ends only when the client disconnects —
    FastAPI/Starlette detects this via request.is_disconnected(); the server
    never calls close() itself, per FR-2.14):
      every ~500ms:
        quotes = [cache.get(t) for t in current_watchlist_tickers() if cache.get(t)]
        yield f"data: {json.dumps([asdict(q) for q in quotes])}\n\n"
    """
```

`D6` DECISION: one SSE `data:` event per ~500ms cycle, carrying a JSON array of all tracked-watchlist tickers' quotes in a single message (batched), rather than one event per ticker — an internal engineering choice since neither the PRD nor the sprint plan specifies per-event granularity, only that every tracked ticker's data is pushed each cycle; batching matches "the simulator computes once per cycle regardless of client count" (FR-2.12) and keeps the per-cycle SSE write count independent of watchlist size. Each array element has the shape `{"ticker": str, "price": float, "previous_price": float, "timestamp": str, "change_direction": "up"|"down"|"flat"}` (`PriceQuote`'s fields, per Sprint 1 §3.4).

`current_watchlist_tickers()` queries Sprint 1's `watchlist` table for the current rows (per FR-2.15, Sprint 2's scope is watchlist tickers only — not `tracked_tickers()` on the provider, which may include tickers added via `track()` for other reasons in later sprints). `A1` ASSUMPTION: the SSE handler re-queries the watchlist table on every cycle (not once at connection open) so a ticker added mid-connection (Sprint 4, later) appears without requiring a reconnect — because PRD FR-4/FR-5b describe "every tracked ticker" without specifying refresh timing, and a stale snapshot would silently miss tickers added after connect; if wrong (e.g. per-connection snapshot is preferred for performance), this is a one-line change to cache the ticker list at connect time instead.

### 3.6 Startup wiring — `backend/market_data/factory.py` and `app/main.py`

Sprint 1's `backend/market_data/factory.py` ships with only a placeholder: the no-key branch returns `NotImplementedProvider` (Sprint 1 §3.4, D4), since no concrete provider existed yet. This sprint replaces that placeholder on the no-key branch only:

```python
# backend/market_data/factory.py (edited this sprint — no-key branch only)
import os
from backend.market_data.cache import PriceCache
from backend.market_data.simulator.provider import SimulatorMarketDataProvider

def get_market_data_provider(cache: PriceCache) -> "MarketDataProvider":
    """Resolved exactly once at process startup, not re-evaluated per request
    (FR-2.6). Signature gains the shared `cache` parameter this sprint so the
    simulator can be constructed against the one process-wide PriceCache
    (§3.4) rather than each implementation inventing its own — Sprint 4's
    MassiveMarketDataProvider branch is unchanged by this edit and continues
    to return its own placeholder/implementation independently."""
    key = os.environ.get("MASSIVE_API_KEY", "").strip()
    if key:
        return MassiveMarketDataProvider(...)   # unchanged — Sprint 4's branch
    return SimulatorMarketDataProvider(cache=cache)   # this sprint's edit (FR-2.5)
```

`app/main.py`'s FastAPI `lifespan` hook (Sprint 1 §3.2: currently calls only `db.init_db()`) gains three steps this sprint, run after `db.init_db()` so the seeded watchlist (US-35) exists first:

```python
# app/main.py (lifespan — edited this sprint)
@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    cache = PriceCache()                          # one process-wide instance (§3.4)
    provider = get_market_data_provider(cache)     # FR-2.5, FR-2.6
    await provider.start()                         # FR-2.3, FR-2.9 — background loop begins
    app.state.price_cache = cache                  # exposed for backend/stream/routes.py (§3.5)
    app.state.market_data_provider = provider
    yield
    await provider.stop()                          # FR-2.8 — clean shutdown, mirrors Protocol contract
```

`backend/stream/routes.py` (§3.5) reads `request.app.state.price_cache` — the same instance the lifespan constructed and handed to the provider — rather than importing or constructing a second cache (FR-2.11).

**A2** ASSUMPTION: `get_market_data_provider()`'s signature changes this sprint to accept `cache: PriceCache` (Sprint 1's version took no arguments and constructed its placeholder internally) — because the simulator must be constructed against the one shared cache instance, and Sprint 1 explicitly deferred the real constructor call; if wrong (e.g. the factory should construct/own the cache itself instead of receiving it), this is a one-line change to `factory.py` and the lifespan call site, with no effect on any FR/AC in this spec.

**Data touched:** no new tables. This sprint reads Sprint 1's `watchlist` table (read-only) and writes/reads the in-process `PriceCache` only.

## 4. Acceptance criteria

| ID | Refines | Given / When / Then | Covers |
|---|---|---|---|
| AC-2.1 | US-1/1 | Given a fresh backend start with simulator mode selected, when `start()` returns from its first setup step, then `get_price(ticker)` returns a non-`None` `PriceQuote` for each of the ten default tickers (AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX) | FR-2.7 |
| AC-2.2 | US-1/2 | Given two tickers with different `TickerParams` (e.g. TSLA volatility 0.55 vs JPM volatility 0.20), when 1000 simulated cycles run with the same random seed sequence, then the resulting price series' standard deviation of per-cycle log-returns differs between the two tickers in the direction implied by their configured volatilities | FR-2.1 |
| AC-2.3 | US-1/3 | Given two tech-group tickers (e.g. AAPL, MSFT) tracked simultaneously, when one cycle's sector shock is strongly positive, then both tickers' idiosyncratic-shock-free component of that cycle's move shares the same sign more often than two tickers in different sector groups, across repeated trials | FR-2.2 |
| AC-2.4 | US-1/4 | Given a long-running simulation (e.g. 2000 cycles) for one ticker, when per-cycle price changes are inspected, then at least one cycle's absolute percentage change falls in `[2%, 5%]` and is distinguishable (by magnitude) from the surrounding GBM-only cycles' typical move size | FR-2.4 |
| AC-2.5 | US-1/5 | Given the background loop is running, when cache writes for one ticker are timestamped across 10 consecutive cycles, then consecutive timestamps are spaced approximately 500ms apart (qualitative tolerance, no numeric band enforced beyond "approximately") | FR-2.3, NFR-2.1 |
| AC-2.6 | US-1/6 | Given 10,000 simulated GBM+jump steps across all ten tickers (including pathological low-price/high-volatility combinations), when every resulting price is inspected, then no price is ≤ 0 | FR-2.16, NFR-2.2 |
| AC-2.7 | US-2/1 | Given `MASSIVE_API_KEY` is unset or an empty string, when `get_market_data_provider()` is called, then it returns a `SimulatorMarketDataProvider` instance and no HTTP/network call is made during that resolution | FR-2.5 |
| AC-2.8 | US-2/2 | Given a fresh database per Sprint 1's lazy-init, when the simulator starts, then it has seed prices for all ten default watchlist tickers with no manual migration step required | FR-2.7 |
| AC-2.9 | US-2/3 | Given the provider has been resolved once at startup, when `MASSIVE_API_KEY` is hypothetically changed in the running process's environment afterward, then the already-resolved provider instance does not change — resolution is not re-evaluated per request | FR-2.6 |
| AC-2.10 | US-5/1 | Given the simulator is running and the watchlist has its default ten tickers, when a client opens `GET /api/stream/prices` via `EventSource`, then it receives `data:` events, each a JSON array covering all ten tickers with the 5 fields `ticker`, `price`, `previous_price`, `timestamp`, `change_direction` | FR-2.10 |
| AC-2.11 | US-5/2 | Given two simultaneous SSE clients connected, when one cache cycle completes, then both clients' next received event for a given ticker report the identical price value for that cycle — confirming one shared cache, not two independent computations | FR-2.11, FR-2.12 |
| AC-2.12 | US-5/3 | Given an open SSE connection, when timestamps of 10 consecutive received events are inspected, then they are spaced approximately 500ms apart | FR-2.13, NFR-2.3 |
| AC-2.13 | US-5/4 | Given an open SSE connection with no client-side disconnect, when 30 seconds elapse, then the server has not closed the connection (no HTTP response completion observed) | FR-2.14, NFR-2.4 |
| AC-2.14 | US-5/5 | Given a ticker exists only as an open position with no watchlist row (a case not yet possible in Sprint 2 since Sprint 3's positions don't exist yet, but exercised here against a manually-inserted `positions` row for forward-compatibility), when the SSE stream computes its tracked set, then that ticker's data is NOT included this sprint — confirmed explicitly out of scope (EC-11, revisited in Sprint 4) | FR-2.15 |

## 5. Edge cases

| ID | Category | Condition | Expected behaviour | Source |
|---|---|---|---|---|
| EC-2.1 | Boundary | GBM step (with or without an event jump) computes a result ≤ 0 | Clamped to `PRICE_FLOOR` (0.01) before being written to the cache | FR-2.16; D2 |
| EC-2.2 | Boundary | A ticker is tracked via `track()` with no `DEFAULT_PARAMS` entry | Assigned a random seed in `[50, 300]` and default drift/volatility (D5); treated as a singleton for sector correlation | D3, D5 |
| EC-2.3 | Concurrency | Multiple SSE clients connect and disconnect at different times during an active simulation | Each client's stream reflects the one shared cache's current state at each cycle it is connected for; no client affects another's view or the simulator's cadence | FR-2.11, FR-2.12 |
| EC-2.4 | Recovery | SSE client's underlying TCP connection drops (e.g. network blip) | Server does not detect/act on this beyond eventually noticing disconnect via `request.is_disconnected()` and ending that generator; recovery is entirely the native `EventSource`'s automatic reconnect, not custom backend logic | FR-2.14, NFR-2.4 |
| EC-2.5 | Lifecycle | `stop()` is called without `start()` ever having been called, or called twice in a row | Returns without raising (idempotent no-op) | Protocol contract (US-36) |
| EC-2.6 | Lifecycle | `start()` is called twice without an intervening `stop()` | `D7` DECISION: the second call MUST NOT spawn a second background loop task (which would double-write the cache every cycle) — the provider stores its running-task state and raises or no-ops on a redundant `start()` call. Chosen as a no-op (log a warning, return) rather than raising, since re-entrant startup paths (e.g. test fixtures) should not crash — internal engineering choice, no PRD text addresses this | D7 |
| EC-2.7 | Input boundary | `get_price()` called for a ticker never tracked | Returns `None`, per Sprint 1's Protocol contract — not an exception | US-36 Protocol contract |
| EC-2.8 | Watchlist/position scope | A ticker is removed from the watchlist (Sprint 4, future) while still held as a position | Out of scope for this sprint's SSE handler (FR-2.15); the simulator's own `tracked_tickers()` is unaffected since Sprint 2 has no code path that calls `untrack()` yet — only Sprint 4's watchlist service will | PRD EC-11; §8 |

## 6. Test cases

| ID | Type | File | Input / steps | Expected | Covers |
|---|---|---|---|---|---|
| TC-2.1 | unit | `backend/tests/test_simulator_provider.py` | Construct `SimulatorMarketDataProvider(cache=PriceCache())` with default tickers, call `.get_price("AAPL")` before `.start()` is ever called | Returns a non-`None` `PriceQuote` with `price == DEFAULT_PARAMS["AAPL"].seed_price` | FR-2.7, AC-2.1 |
| TC-2.2 | unit | `backend/tests/test_simulator_provider.py` | Call `await provider.start()` directly, wait ~1.2s (3 cycles), then call `await provider.stop()` directly | `start()` returns without raising; `stop()` returns without raising and cancels the loop task (assert task is done/cancelled); `provider.get_price("AAPL")` reflects a changed price vs. the seed | FR-2.8, FR-2.9 |
| TC-2.3 | unit | `backend/tests/test_simulator_provider.py` | Call `provider.tracked_tickers()` directly on a freshly constructed provider with default tickers | Returns the exact 10-ticker set `{AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX}` | FR-2.8, AC-2.1 |
| TC-2.4 | unit | `backend/tests/test_simulator_provider.py` | Call `provider.track("PYPL")` directly, then `provider.tracked_tickers()` and `provider.get_price("PYPL")` | `"PYPL"` is in the returned set; `get_price("PYPL")` returns a `PriceQuote` with `price` in `[50, 300]` | FR-2.8, D5, EC-2.2 |
| TC-2.5 | unit | `backend/tests/test_simulator_provider.py` | Call `provider.track("ZCORP")` then `provider.untrack("ZCORP")` directly, then `provider.tracked_tickers()` | `"ZCORP"` is absent from the returned set | FR-2.8 |
| TC-2.6 | unit | `backend/tests/test_simulator_provider.py` | Each of the six Protocol methods (`start`, `stop`, `get_price`, `tracked_tickers`, `track`, `untrack`) called directly, in isolation, on `SimulatorMarketDataProvider` (not via any integration/HTTP path) | Each call succeeds with the exact return type/behavior documented in §3.3 — one assertion block per method, confirming direct-call Protocol conformance independent of any integration test | FR-2.8, FR-2.9 |
| TC-2.7 | property | `backend/tests/test_gbm_engine.py` | `step_price()` called 10,000 times with randomized `current_price` in `[0.01, 1000]`, randomized shocks in `[-5, 5]`, and `TickerParams` drawn from realistic ranges | Every returned value is `> 0` (never ≤ `PRICE_FLOOR`'s boundary from below) | FR-2.16, NFR-2.2, AC-2.6, EC-2.1 |
| TC-2.8 | unit | `backend/tests/test_gbm_engine.py` | `step_price()` called with `volatility=0.55` (TSLA-like) vs `volatility=0.20` (JPM-like), same `dt`/shocks, 1000 trials each, log-return std dev computed per set | TSLA-like set's log-return std dev is measurably larger than JPM-like set's | FR-2.1, AC-2.2 |
| TC-2.9 | unit | `backend/tests/test_gbm_engine.py` | Two tickers in the same sector group stepped across 500 cycles with shared `sector_shock` per cycle vs. two tickers in different singleton groups stepped the same way | Same-sector pair's per-cycle move-sign agreement rate is higher than the cross-group pair's, across the 500 cycles | FR-2.2, AC-2.3 |
| TC-2.10 | unit | `backend/tests/test_gbm_engine.py` | `maybe_event_jump()` called 100,000 times with `jump_probability=0.02` on a fixed input price | Approximately 2% of calls return a value differing from the input by `[2%, 5%]`; the rest return the unmodified input | FR-2.4, AC-2.4 |
| TC-2.11 | integration | `backend/tests/test_sse_stream.py` | Start the simulator provider, start the FastAPI app, open `GET /api/stream/prices` with an SSE test client, read 2 consecutive events | Each event parses as a JSON array of 10 objects, each with the 5 keys `ticker`, `price`, `previous_price`, `timestamp`, `change_direction` | FR-2.10, FR-2.15, AC-2.10 |
| TC-2.12 | integration | `backend/tests/test_sse_stream.py` | Open two concurrent SSE connections against the same running app/cache; capture the next event received by each for ticker `AAPL` | Both captured `AAPL` price values for the same cycle are bit-for-bit equal | FR-2.11, FR-2.12, AC-2.11 |
| TC-2.13 | integration | `backend/tests/test_sse_stream.py` | Open one SSE connection, record wall-clock arrival time of 10 consecutive events | Median inter-arrival gap is within a qualitative tolerance band of 500ms (e.g. 300-900ms, accounting for test-runner jitter — no hard SLO exists) | FR-2.13, NFR-2.3, AC-2.12 |
| TC-2.14 | integration | `backend/tests/test_sse_stream.py` | Open one SSE connection and do not disconnect; wait 30s wall-clock inside the test | No `StopIteration`/response-completion observed from the server side; the connection is still readable | FR-2.14, NFR-2.4, AC-2.13 |
| TC-2.15 | integration | `backend/tests/test_sse_stream.py` | Manually insert a `positions`-only row (no corresponding `watchlist` row) for a ticker (e.g. `"ZZZZ"`) directly via SQL, then read one SSE event | `"ZZZZ"` is absent from the event's ticker list — confirming Sprint 2's scope is watchlist-only, per FR-2.15 | FR-2.15, AC-2.14, EC-2.8 |
| TC-2.16 | unit | `backend/tests/test_simulator_provider.py` | Call `provider.stop()` on a provider where `start()` was never called | Returns without raising | EC-2.5 |
| TC-2.17 | unit | `backend/tests/test_simulator_provider.py` | Call `await provider.start()` twice in a row without an intervening `stop()` | Second call does not spawn a second concurrent loop task (assert only one task reference exists on the provider after both calls); no raised exception reaches the caller | D7, EC-2.6 |
| TC-2.18 | unit | `backend/tests/test_simulator_provider.py` | Call `provider.get_price("NEVERTRACKED")` for a ticker never passed to `track()` | Returns `None` | EC-2.7 |
| TC-2.19 | unit | `backend/tests/test_simulator_provider.py` | Call `await provider.start()` directly, record `cache.get(ticker).timestamp` for one ticker at 5 consecutive points spaced by `await asyncio.sleep(0.5)` | Consecutive timestamps are each roughly 500ms apart (qualitative tolerance) | FR-2.3, AC-2.5 |
| TC-2.20 | unit | `backend/tests/test_market_data_factory.py` | Unset `MASSIVE_API_KEY` (and separately set it to `""`), call `get_market_data_provider()`, and assert no `httpx`/`requests` call is made (mock/patch the HTTP client to fail the test if invoked) | Returns a `SimulatorMarketDataProvider` instance in both cases; the HTTP-client mock is never called | FR-2.5, AC-2.7 |
| TC-2.21 | integration | `backend/tests/test_startup_seed.py` | With no `MASSIVE_API_KEY` set, run the app's startup lifespan against a fresh (Sprint 1 lazy-init) DB, then call `provider.get_price(t)` for each of the ten default tickers | All ten calls return non-`None` `PriceQuote`s with no manual migration step | FR-2.7, AC-2.8 |
| TC-2.22 | unit | `backend/tests/test_market_data_factory.py` | Call `get_market_data_provider()` once to obtain `provider_a`; mutate `os.environ["MASSIVE_API_KEY"] = "nowset"` in the test process; call `provider.get_price(...)` on the already-resolved `provider_a` instance (not a fresh factory call) | `provider_a` remains a `SimulatorMarketDataProvider` and continues operating unchanged — confirming resolution happened once and is not re-evaluated per call | FR-2.6, AC-2.9 |
| TC-2.23 | integration | `backend/tests/test_sse_stream.py` | Open 3 SSE connections at staggered times (one, wait 2 cycles, open a second, wait 2 cycles, open a third, then close the first); inspect the remaining two connections' subsequent events | Each still-open connection continues receiving correct, independent event streams unaffected by another client's connect/disconnect; the simulator's cadence/cache is unaffected | FR-2.11, FR-2.12, EC-2.3 |
| TC-2.24 | integration | `backend/tests/test_sse_stream.py` | Open an SSE connection, then simulate an abrupt client-side drop (close the underlying transport without a clean disconnect handshake) | The server's `request.is_disconnected()` eventually reports `True` and the generator exits cleanly; no exception propagates out of the route handler; the server never calls a custom reconnect routine — recovery is left to the client's own `EventSource` | FR-2.14, EC-2.4 |

## 7. Constitution and non-functional checks

| Principle / NFR | How this sprint meets it | Verified by |
|---|---|---|
| I. Fixed v1 Scope, No Silent Expansion | Only US-1/US-2/US-5's simulator + SSE scope ships; Massive polling (Sprint 4), trading engine (Sprint 3), and any frontend component remain untouched | review check against §8 |
| II. One Shared Validation Path | Not directly applicable — this sprint has no trade/watchlist mutation path; the shared cache's single-writer discipline is the analogous "one path" for price data | FR-2.11, TC-2.12 |
| III. Simulated Money, Honest Framing | Not applicable this sprint — no UI/disclaimer exists yet (Sprint 6) | review check (deferred) |
| IV. Data Integrity Over Features | Price cache never holds a non-positive value (FR-2.16/NFR-2.2); SSE reads never produce two inconsistent views of the same cycle (FR-2.11/FR-2.12) | TC-2.7, TC-2.12 |
| V. Single-User Simplicity by Design | No auth/session/multi-tenant scaffolding added; `PriceCache` and `SimulatorMarketDataProvider` are single-process, in-memory, no networked store | review check |
| VI. Test-Gated Delivery | pytest coverage exists for GBM math, Protocol conformance (all six methods called directly, TC-2.6), SSE cadence/shared-cache behavior, and every edge case this sprint identifies | TC-2.1 through TC-2.24 |
| VII. Process Fit for a Solo Build | No velocity/analytics tracking introduced by this spec | review check |
| NFR-1 (streaming cadence) | ~500ms cadence verified both at the cache-write level (TC-2.?/AC-2.5) and the SSE-push level (TC-2.13/AC-2.12) | TC-2.13 |
| ADR-007 (interface conformance) | `SimulatorMarketDataProvider` implements all six Protocol methods literally, each exercised by a direct unit-level call (TC-2.1 through TC-2.6), not only indirectly via integration tests — mirrors Sprint 4's sibling implementation and avoids repeating Sprint 4's round-1 audit finding | TC-2.1, TC-2.2, TC-2.3, TC-2.4, TC-2.5, TC-2.6 |

## 8. Out of scope

- Trade execution, portfolio endpoints, `GET /api/portfolio` (Sprint 3)
- `backend/watchlist/**` — add/remove endpoints, mode-dependent ticker validation, Massive lookup-skip-on-duplicate (Sprint 4)
- `backend/market_data/massive/**` — the Massive REST client implementation of the same Protocol (Sprint 4, parallel sibling)
- Including position-only (watchlist-removed) tickers in the SSE stream — deferred until Sprint 3's positions and Sprint 4's watchlist-removal both exist (PRD EC-11; FR-2.15)
- Any frontend consumption of the SSE stream — watchlist panel, flash animation, connection dot (Sprint 5)
- `LLM_MOCK`, chat integration, AI-initiated price/ticker actions (Sprint 7)
- Full Docker multi-stage build, start/stop scripts (Sprint 9)

## 9. Open items

- **A2** ASSUMPTION: `get_market_data_provider()` gains a `cache: PriceCache` parameter this sprint (Sprint 1's version took none) so the simulator is constructed against the one shared process-wide cache instance — because Sprint 1 deferred the real constructor call and the cache must be shared, not re-created; if wrong (factory should own/construct the cache itself), it's a one-line change to `backend/market_data/factory.py` and the `app/main.py` lifespan call site, with no effect on this sprint's FRs/ACs.
- **A1** ASSUMPTION: the SSE handler re-queries the `watchlist` table every cycle rather than snapshotting it once at connection open, so a ticker added mid-connection is picked up without a client reconnect — because PRD FR-4/FR-5b do not specify refresh timing and a stale per-connection snapshot would silently under-report; if wrong: cache the ticker list once at connect time instead, a one-line change to `backend/stream/routes.py`.
- **D1** DECISION: exact per-ticker `seed_price`/`drift`/`volatility` constants in `DEFAULT_PARAMS` — internal engineering choice; idea.md §6 asks only for a "curated seed price" and "configurable drift/volatility," no exact numbers exist anywhere in the sources.
- **D2** DECISION: `PRICE_FLOOR = 0.01` as the non-positive-price clamp value — smallest unit matching the schema's `REAL` price columns; any positive floor satisfies the sprint-plan's "implementation must floor/clamp" instruction.
- **D3** DECISION: fixed sector `correlation = 0.6`, with singleton groups (TSLA, NFLX) mathematically falling out of the same formula with no special-cased branch — internal engineering choice; no numeric correlation target exists in any source.
- **D4** DECISION: `jump_probability = 0.02` per ticker per cycle — internal engineering choice; the sprint plan specifies jump magnitude (2-5%) and "distinguishable from normal noise," not frequency.
- **D5** DECISION: a `track()`-ed ticker with no curated params gets a random seed in `[50, 300]` and default drift/volatility — mirrors idea.md §6's "random seed price in the $50-300 range and default GBM params" language, and is required for Sprint 4's `add_ticker`/FR-4.7 to function against this provider; implemented here because it lives inside this sprint's `**Touches:**` (`backend/market_data/simulator/**`).
- **D6** DECISION: SSE pushes one batched JSON-array event per cycle (all tracked-watchlist tickers in one `data:` message) rather than one event per ticker — internal engineering choice; neither the PRD nor the sprint plan specifies per-event granularity.
- **D7** DECISION: a redundant `start()` call (while already started) is a no-op rather than a raised exception — internal engineering choice to keep re-entrant startup/test fixtures safe; no PRD text addresses this lifecycle edge.

## 10. Coverage

`python3 .claude/agents/technical-product-manager/skills/tracing-spec-coverage/scripts/check_spec.py planning/specs/sprint-2.md --plan planning/sprint.md --sprint 2` → `OK`
