# Spec: Sprint 4 — Massive API Client & Watchlist Management

**Track:** default  **Stories:** US-3, US-4, US-26  **Status:** ready
**Sources:** `agent-docs/idea.md` §8; `planning/product-req-document(PRD).md` §6 (FR-1, FR-3, FR-5, FR-5b, FR-11, FR-34, FR-35), §7 (NFR-1), §10 (R3); `planning/sprint.md` Sprint 4; constitution v1.0.0
**Depends on:** Sprint 2 (corrected 2026-10-09 — Sprint 4 was originally parallel to Sprint 2 depending only on Sprint 1, but this sprint's factory-wiring work requires the `cache: PriceCache` parameter Sprint 2 adds to `get_market_data_provider()`; making Sprint 4 depend on Sprint 2 directly removes the ambiguity about signature availability). This includes Sprint 1's market-data interface contract that Sprint 2 itself builds on (US-36 — backend selection by `MASSIVE_API_KEY`, per-ticker data shape ticker/price/previous-price/timestamp/change-direction, shared in-memory price-cache contract with one writer/many readers; US-35's `watchlist` table with `UNIQUE(user_id, ticker)`)
**Touches:** `backend/market_data/massive/**`, `backend/watchlist/**`, `backend/market_data/factory.py` (Massive branch only — Sprint 2's no-key/simulator branch is unchanged by this sprint; see §3), `app/main.py` (exactly one line: `app.include_router(watchlist_router)` — user-approved 2026-10-10, same exception as Sprint 3's; the router is defined in `backend/watchlist/routes.py`; this is the only edit to `app/main.py`)

<!-- Status is "ready" only when section 9 has no open Q or C. -->

## 1. User scenarios

**Primary flow (US-3 — the trader, real quotes).** The trader sets `MASSIVE_API_KEY` in the environment before starting the backend. On startup, the market-data abstraction (per Sprint 1's interface) selects the Massive implementation instead of the simulator. A background poller fetches quotes for every ticker currently on the watchlist or held as an open position, on an interval governed by the configured Massive tier, and writes results into the same shared price cache the simulator would have written to. The trader sees real quotes flow through the existing SSE stream and chat context with no code change required anywhere downstream of the cache.

**Primary flow (US-4 — the trader, add any ticker).** The trader types a ticker not in the default ten into the watchlist add control. In simulator mode the ticker is accepted unconditionally and seeded with a random price if uncurated. In Massive mode the backend performs a lookup call before accepting; an unresolvable symbol is rejected with a 400 and no row is written. Adding a ticker already on the watchlist is always a 200 no-op — in Massive mode this bypasses the lookup call entirely, so a duplicate add never incurs the extra API cost in a tier where request budget is scarce.

**Primary flow (US-26 — the trader, remove a ticker).** The trader removes a ticker that is no longer interesting. If an open position exists in that ticker, the position, its price streaming, and portfolio totals are untouched — only watchlist membership changes. Removing a ticker not on the watchlist returns 404.

**Alternate flows.**
- The trader runs without `MASSIVE_API_KEY` set (unset or empty string): Sprint 1's interface selects the simulator; this sprint's Massive code path is never invoked (covered by Sprint 1/2, out of scope here — see §8).
- A Massive poll or lookup call is rate-limited mid-cycle: that cycle is skipped, the cache keeps its last written values, and the next scheduled poll retries — no error is surfaced to any client.
- The AI chat backend (Sprint 7) later calls the same add/remove functions this sprint defines, for the identical validation behavior described above (Constitution Principle II) — see §3's module-level contract.

## 2. Functional requirements

| ID | Requirement | Source |
|---|---|---|
| FR-4.1 | The Massive market-data implementation MUST be selected (per Sprint 1's interface contract) when `MASSIVE_API_KEY` is non-empty at startup | PRD FR-1; US-36 |
| FR-4.2 | In Massive mode, the system MUST poll the Massive REST API for the union of all watchlist tickers and all tickers with an open position, on a tier-governed interval (15s on the free tier; 2-15s on paid tiers, per the configured tier) | PRD FR-3 |
| FR-4.3 | The Massive implementation MUST write parsed quotes into the same shared in-memory price-cache contract Sprint 1 defines (ticker, latest price, previous price, timestamp) — the same shape and cache instance the simulator would write to | PRD FR-5b; US-36 |
| FR-4.4 | The Massive implementation MUST be behaviorally conformant to Sprint 1's market-data interface: no code downstream of the cache (SSE stream, chat context) changes when the backend swaps from simulator to Massive | PRD FR-1; constitution Technical Constraints (ADR-007) |
| FR-4.5 | If a scheduled poll is rate-limited, the system MUST skip that cycle, retry on its next scheduled interval, and MUST NOT surface an error to any client for that skip | PRD EC-9 (resolved 2026-10-09; see A1) |
| FR-4.6 | `POST /api/watchlist` MUST validate the submitted ticker per the active market-data backend: simulator mode accepts any non-empty ticker string unconditionally; Massive mode resolves the ticker via a lookup call before accepting | PRD FR-5 |
| FR-4.7 | In simulator mode, a ticker not already seeded with curated parameters MUST be assigned a random seed price in the $50-300 range and default GBM parameters before being treated as any other tracked ticker | PRD FR-5; idea.md §6 |
| FR-4.8 | `POST /api/watchlist` for a ticker already present in the caller's watchlist (per the `UNIQUE(user_id, ticker)` constraint) MUST return 200 with no new row created, and MUST skip backend validation (the Massive lookup call) entirely for that request — regardless of active mode | PRD FR-5 (resolved 2026-10-09) |
| FR-4.9 | In Massive mode, a ticker that does not resolve via the lookup call MUST return 400 with body `{"error": "<message>"}` and MUST NOT create a watchlist row | PRD FR-5; EC-8 |
| FR-4.9a | In Massive mode, if the add-time lookup call (`POST /api/watchlist`, not a scheduled poll) is rate-limited, `add_ticker` MUST treat it identically to an unresolvable symbol: raise `WatchlistError`, which the route maps to HTTP 400 `{"error": "<message>"}` (same response shape as FR-4.9/EC-8), and MUST NOT create a watchlist row. No distinct retryable response is returned. This is intentionally different from the scheduled-poll rate-limit case (FR-4.5, skip-and-retry-silently): an explicit, user-initiated add action deserves immediate feedback, unlike invisible background polling — the two are not in conflict, they are deliberately different behaviors for different triggers (user-confirmed 2026-10-09) | PRD FR-5 (Q1 resolved 2026-10-09) |
| FR-4.10 | `DELETE /api/watchlist/{ticker}` for a ticker not present in the caller's watchlist MUST return 404 with body `{"error": exc.message}`, where `exc` is the `WatchlistNotFoundError` raised by `remove_ticker` and `exc.message` is exactly `Ticker '<ticker>' not found on watchlist` (see FR-4.21) | PRD FR-34; user decision 2026-10-10 (D5) |
| FR-4.11 | `DELETE /api/watchlist/{ticker}` for a ticker present in the watchlist MUST remove the watchlist row only; it MUST NOT alter, remove, or otherwise affect any row in `positions`, `portfolio_snapshots`, or `trades` for that ticker | PRD FR-11 |
| FR-4.12 | A ticker with an open position but no watchlist row MUST continue to be included in the union polled/streamed by the active market-data backend (Massive or simulator), independent of watchlist membership | PRD FR-11; EC-11 (Sprint 2 streaming side; this sprint owns the Massive polling-union side) |
| FR-4.13 | All validation failures from `POST /api/watchlist` MUST use the uniform `{"error": "..."}` body with HTTP 400, matching the error-body convention used by `POST /api/portfolio/trade` | PRD FR-35 |
| FR-4.14 | The watchlist add/remove logic MUST be implemented as functions/module-level entry points callable independently of the HTTP layer, with the exact signature in §3, so Sprint 7's AI chat backend can call the identical validation/execution path (Constitution Principle II) rather than duplicating it | Constitution Principle II; A2 |
| FR-4.15 | If `MASSIVE_API_KEY` is set to a non-empty value but Massive rejects it as invalid (auth failure, e.g. 401/403) during startup's backend-selection check, the backend MUST fail startup with a clear error identifying the invalid-key cause, and MUST NOT silently fall back to the simulator | PRD FR-1 (Q2 resolved 2026-10-09) |
| FR-4.16 | `backend/market_data/factory.py`'s `get_market_data_provider(cache)` MUST, on its Massive (non-empty-key) branch, replace Sprint 2's placeholder comment with a real `return MassiveMarketDataProvider(api_key=key, tier=tier, cache=cache)` construction call, using the exact `cache: PriceCache` parameter Sprint 2 (§3.6) added to this function's signature — not a different signature. The no-key/simulator branch (Sprint 2's) is unchanged by this sprint. This sprint depends on Sprint 2 directly for this signature (see **Depends on**, corrected 2026-10-09) | PRD FR-1; ADR-007; `planning/sprint.md` Sprint 4 Touches (user decision 2026-10-09) |
| FR-4.17 | `app/main.py` MUST register the watchlist router with exactly one added line, `app.include_router(watchlist_router)`, where the router is defined in `backend/watchlist/routes.py`; this is the only edit to `app/main.py` this sprint, so `POST /api/watchlist`, `DELETE /api/watchlist/{ticker}` and `GET /api/watchlist` are reachable on the running app | `planning/sprint.md` Sprint 4 Touches (user decision 2026-10-10); Sprint 3 S3-F7 |
| FR-4.18 | `GET /api/watchlist` MUST return HTTP 200 with a JSON array containing one element per `watchlist` row of `user_id='default'`, ordered by `added_at` ascending then `ticker` ascending; an empty watchlist returns `[]` | idea.md §8; US-4 AC (user decision 2026-10-10) |
| FR-4.19 | Each `GET /api/watchlist` element MUST be `{"ticker", "price", "previous_price", "timestamp", "change_direction"}`, with the four quote fields taken from the shared price cache (same field names and types as the SSE payload, Sprint 2 §3.5/D6); when the ticker has no cached quote yet, the four quote fields MUST be `null` and the element is still listed | idea.md §8; Sprint 2 §3.5/D6 |
| FR-4.20 | `GET /api/watchlist` MUST list only watchlist rows: a ticker held only as a position and not on the watchlist MUST NOT be listed. It MUST be read-only: no row written, no `track`/`untrack` call, no cache write | US-4 AC (user decision 2026-10-10); Constitution Principle IV |
| FR-4.21 | `WatchlistNotFoundError(ticker)` MUST carry a `.message` attribute equal to `Ticker '<ticker>' not found on watchlist`, built in one place from a module-level constant template in `backend/watchlist/service.py`; the DELETE route MUST return `404 {"error": exc.message}` and Sprint 7's chat executor MUST reuse `exc.message`, never a copy of the literal | US-26 AC (user decision 2026-10-10); Constitution Principle II |

**Success criteria:** With `MASSIVE_API_KEY` unset, no market-data behaviour outside `backend/market_data/massive/**` changes (the new watchlist routes and the one `app/main.py` include line are the only other changes) (verified by Sprint 1/2's existing tests continuing to pass unmodified). With it set, the watchlist and open-position tickers' prices update from real Massive quotes within one tier-governed poll interval of a watchlist change, and the add/remove endpoints apply the same accept/reject rules Sprint 1-3 downstream consumers already expect.

## 3. Interfaces and data

**Massive client module — `backend/market_data/massive/client.py`**

`MassiveMarketDataProvider` literally implements Sprint 1's `MarketDataProvider` Protocol (§3.4 there): `start()`, `stop()`, `get_price(ticker)`, `tracked_tickers()`, `track(ticker)`, `untrack(ticker)`. `track`/`untrack` are how this provider learns what to poll — there is no separate DB-query callback. `_poll_once`, `_lookup`, and `_check_auth` are internal helpers invoked from the six Protocol methods and from the watchlist-add validation path (FR-4.6/4.9) and startup (FR-4.15).

```python
class MassiveMarketDataProvider:  # implements US-36's MarketDataProvider Protocol
    def __init__(self, api_key: str, tier: str, cache: PriceCache) -> None:
        """`_tickers: set[str]` starts seeded from the union of current watchlist
        + open-position tickers at construction time (one-time DB read performed
        by the factory/caller before instantiation — not a recurring callback);
        thereafter it is mutated only via track()/untrack()."""

    async def start(self) -> None:
        """Called once at app startup (Protocol contract). First calls
        self._check_auth() and lets InvalidApiKey propagate uncaught (FR-4.15,
        AC-4.1a) — startup fails rather than silently falling back to the
        simulator. On success, spawns the background poll loop task, which
        calls self._poll_once() every interval = 15s (free tier) or the
        configured value in [2, 15]s (paid tier)."""

    async def stop(self) -> None:
        """Cancels/awaits the background poll loop task cleanly (used by tests
        and shutdown)."""

    def get_price(self, ticker: str) -> PriceQuote | None:
        """Read-only passthrough to `cache.get(ticker)`, per the Protocol."""

    def tracked_tickers(self) -> set[str]:
        """Returns `self._tickers` (the current set this provider polls)."""

    def track(self, ticker: str) -> None:
        """Adds `ticker` to `self._tickers` so the next poll cycle includes it
        (FR-1.7/S1 AC-1.15). Called by `backend/watchlist/service.py`'s
        `add_ticker` after a successful add (FR-4.2's union is now maintained
        incrementally via track/untrack, not re-queried from the DB each
        cycle)."""

    def untrack(self, ticker: str) -> None:
        """Removes `ticker` from `self._tickers` unconditionally. This method
        performs NO position check itself — removal safety is entirely the
        caller's responsibility. Callers MUST verify no open position exists
        for `ticker` before calling untrack() — see service.py's
        `remove_ticker`, which only calls this method after confirming (via a
        `positions` query) that none remains (FR-4.12/EC-4.5: a position-only
        ticker must stay tracked). Calling untrack() for a ticker that still
        has an open position is a caller bug, not something this method
        guards against."""

    async def _poll_once(self) -> None:
        """Internal: each cycle, call the Massive REST quote endpoint for
        `self._tickers`; on success, write each result into `cache` using
        US-36's cache contract (ticker, price, previous_price=cache's prior
        price for that ticker, timestamp=now, change_direction derived from
        price vs previous). On a rate-limited response for the whole call:
        skip this cycle (no cache write, no exception propagated), log, and
        return — the next scheduled interval retries per FR-4.5."""

    async def _lookup(self, ticker: str) -> QuoteResult:
        """Internal: single on-demand call used by watchlist add validation
        (FR-4.6/4.9). Returns QuoteResult(resolved=True, price=...,
        previous_price=..., timestamp=...) on success. Returns
        QuoteResult(resolved=False) if the symbol does not resolve. Raises
        RateLimited if the call itself is rate-limited; the caller (watchlist
        add handler) catches RateLimited and treats it identically to an
        unresolved symbol (FR-4.9a): raises WatchlistError, producing the same
        400 {"error": "..."} response as EC-8's unresolvable-symbol case — no
        distinct retryable response."""

    async def _check_auth(self) -> None:
        """Internal: called once from start() before the poll loop begins, to
        confirm `api_key` is accepted by Massive. Raises InvalidApiKey if
        Massive's auth rejects the key (FR-4.15)."""
```

`QuoteResult`, `RateLimited`, and `InvalidApiKey` are plain dataclasses/exceptions local to this module; they are not part of Sprint 1's shared interface (that interface governs the Protocol, `PriceQuote`, and `PriceCache` contract only, per US-36's AC).

**Factory wiring — `backend/market_data/factory.py` (Massive branch only)**

Sprint 2 (§3.6 there) edited this file's no-key/simulator branch and left the Massive branch as a placeholder comment (`return MassiveMarketDataProvider(...)   # unchanged — Sprint 4's branch`), on the function signature Sprint 2 established: `get_market_data_provider(cache: PriceCache) -> "MarketDataProvider"`. This sprint depends on Sprint 2 for that signature (see **Depends on**, corrected 2026-10-09) and owns, and only owns, the Massive branch of that same function:

```python
# backend/market_data/factory.py (edited this sprint — Massive branch only)
import os
from market_data.cache import PriceCache
from market_data.massive.client import MassiveMarketDataProvider

def get_market_data_provider(cache: PriceCache) -> "MarketDataProvider":
    key = os.environ.get("MASSIVE_API_KEY", "").strip()
    if key:
        tier = os.environ.get("MASSIVE_TIER", "free").strip().lower()  # A6
        return MassiveMarketDataProvider(api_key=key, tier=tier, cache=cache)   # this sprint's edit (FR-4.16)
    return SimulatorMarketDataProvider(cache=cache)   # unchanged — Sprint 2's branch
```

This sprint does not alter the function's signature, the no-key branch, or any caller of `get_market_data_provider()` (Sprint 2's `app/main.py` lifespan already calls it with `cache` and already handles both branches' return value identically, per ADR-007 conformance) — only the body of the `if key:` branch changes, replacing the placeholder with a real construction call.

**Watchlist module — `backend/watchlist/service.py`** (the Sprint-7-reusable contract; Constitution Principle II)

```python
@dataclass
class WatchlistResult:
    status: Literal["added", "already_present", "removed"]
    ticker: str

class WatchlistError(Exception):
    """Raised for a 400-equivalent validation failure. `.message` is the exact
    text to place in the `{"error": "..."}` response body."""
    def __init__(self, message: str): ...

NOT_FOUND_MESSAGE = "Ticker '{ticker}' not found on watchlist"   # the one place the text is defined

class WatchlistNotFoundError(Exception):
    """Raised for a 404-equivalent: ticker not present in the caller's watchlist
    on remove. `.message` == NOT_FOUND_MESSAGE.format(ticker=ticker) (FR-4.21).
    The DELETE route returns 404 {"error": exc.message}; Sprint 7's chat
    executor reuses exc.message, never a copy of the literal."""
    def __init__(self, ticker: str):
        self.ticker = ticker
        self.message = NOT_FOUND_MESSAGE.format(ticker=ticker)
        super().__init__(self.message)

def list_watchlist(user_id: str, cache: PriceCache) -> list[dict]:
    """Read-only (FR-4.20). Returns one dict per watchlist row of `user_id`,
    ordered by added_at ASC, ticker ASC (FR-4.18), each
    {ticker, price, previous_price, timestamp, change_direction} from
    cache.get(ticker); the four quote fields are None when cache.get returns
    None (FR-4.19). Position-only tickers are not listed."""

async def add_ticker(user_id: str, ticker: str) -> WatchlistResult:
    """
    1. Normalize `ticker` per D2.
    2. Query `watchlist` for an existing (user_id, ticker) row.
       - If found: return WatchlistResult("already_present", ticker) immediately.
         No backend validation call is made (FR-4.8) — this check MUST happen
         before any call into the active market-data provider's lookup/seed path.
    3. Not found: validate per active provider.
       - Simulator mode: accept unconditionally; if ticker has no curated seed,
         assign random seed price in [50, 300] and default GBM params (FR-4.7).
       - Massive mode: call provider._lookup(ticker) (internal helper on
         MassiveMarketDataProvider). Unresolved -> raise WatchlistError("<message>")
         (FR-4.9), no row written.
    4. Insert watchlist row (id=uuid4, user_id, ticker, added_at=now).
    5. Call provider.track(ticker) — the active MarketDataProvider's Protocol
       method (US-36) — so the provider's own tracked-ticker set picks up the
       new ticker for its next poll/update cycle. This is the sole mechanism
       by which a provider learns about a newly added ticker; no DB-query
       callback is used.
    6. Return WatchlistResult("added", ticker).
    """

async def remove_ticker(user_id: str, ticker: str) -> WatchlistResult:
    """
    1. Query `watchlist` for (user_id, ticker).
       - Not found: raise WatchlistNotFoundError(ticker) (FR-4.10, FR-4.21).
    2. Delete only the watchlist row. MUST NOT touch `positions`, `trades`,
       or `portfolio_snapshots` (FR-4.11).
    3. If no open position remains for `ticker` (query `positions`), call
       provider.untrack(ticker) — the Protocol method (US-36) — so the
       provider stops polling/tracking it. If an open position does remain
       (FR-4.12/EC-4.5), do NOT call untrack(ticker): the provider must keep
       tracking it.
    4. Return WatchlistResult("removed", ticker).
    """
```

This is the exact signature Sprint 7's AI chat backend cites: `add_ticker(user_id, ticker) -> WatchlistResult` raises `WatchlistError` (-> chat `errors[]` entry, type `"watchlist"`) or returns a result consumed into `watchlist_changes_applied`; `remove_ticker` likewise, with `WatchlistNotFoundError` mapped to a chat-level error entry rather than a bare 404 (chat has no HTTP status to return — see A3).

**HTTP routes — `backend/watchlist/routes.py`**

```
POST /api/watchlist
  Request body: {"ticker": "<string>"}
  -> calls add_ticker(user_id="default", ticker=body.ticker)
  -> "added" or "already_present": 200 {"ticker": "<ticker>", "status": "<status>"}
  -> WatchlistError raised: 400 {"error": "<message>"}

DELETE /api/watchlist/{ticker}
  -> calls remove_ticker(user_id="default", ticker=path.ticker)
  -> "removed": 200 {"ticker": "<ticker>", "status": "removed"}
  -> WatchlistNotFoundError raised: 404 {"error": exc.message}
     (exc.message == "Ticker '<ticker>' not found on watchlist", defined once in service.py, FR-4.21)

GET /api/watchlist
  -> calls list_watchlist(user_id="default", cache=request.app.state.price_cache)
     (the same cache instance Sprint 2's lifespan builds, Sprint 2 §3.5)
  -> 200 [ {"ticker": "<t>", "price": <float|null>, "previous_price": <float|null>,
            "timestamp": "<iso|null>", "change_direction": "up"|"down"|"flat"|null}, ... ]
     ordered by added_at ASC then ticker ASC; [] when the watchlist is empty
```

**Router registration — `app/main.py`.** The router (`watchlist_router`) is defined in `backend/watchlist/routes.py`. This sprint adds exactly one line to `app/main.py`, `app.include_router(watchlist_router)` (user-approved 2026-10-10, same exception as Sprint 3's S3-F7), and nothing else there. Sprint 3 also edits one line of `app/main.py` (`app.include_router(portfolio_router)`); the two sprints each add their own separate include line and MUST NOT edit the same line. Per the `planning/sprint.md` parallelism note, Sprints 3 and 4 have intersecting `**Touches:**` on `app/main.py`, so the scheduler runs them one after the other (it never co-schedules sprints whose Touches intersect).

`user_id` is always the hardcoded `"default"` string per constitution Principle V / NFR-10 (no auth in v1) — not a request parameter.

**Data touched:** `watchlist` table (Sprint 1's schema, written via `add_ticker`/`remove_ticker`, read via `list_watchlist`, and no other access — no new tables, no schema change in this sprint).

## 4. Acceptance criteria

| ID | Refines | Given / When / Then | Covers |
|---|---|---|---|
| AC-4.1 | S4-US3/1 | Given `MASSIVE_API_KEY` is set to a non-empty value at startup, when the backend starts, then the Massive implementation is selected and no simulator GBM task runs | FR-4.1 |
| AC-4.1a | S4-US3/1a | Given `MASSIVE_API_KEY` is set to a non-empty value that Massive rejects as invalid, when the backend starts, then startup fails with a clear error and the backend does not fall back to the simulator | FR-4.15 |
| AC-4.12 | S4-US3/1b | Given `MASSIVE_API_KEY` is set to a non-empty value, when `get_market_data_provider(cache)` is called, then it returns a real `MassiveMarketDataProvider` instance (not the simulator, not a stub/placeholder), constructed with that same `cache` instance | FR-4.16 |
| AC-4.2 | S4-US3/2 | Given the watchlist contains 3 tickers and one additional ticker has an open position but is not on the watchlist, when a poll cycle runs, then the Massive client requests quotes for the union of all 4 tickers | FR-4.2, FR-4.12 |
| AC-4.3 | S4-US3/3 | Given a scheduled poll call returns a rate-limited response, when the poller handles that response, then the cache is left unchanged, no exception propagates to callers, and no error is surfaced to the SSE stream or chat context for that cycle | FR-4.5 |
| AC-4.4 | S4-US3/4 | Given the Massive implementation completes a poll cycle successfully, when it writes results, then every entry in the shared cache has the ticker/price/previous-price/timestamp/change-direction shape Sprint 1 defines, identical in shape to what the simulator writes | FR-4.3, FR-4.4 |
| AC-4.5 | S4-US4/1 | Given simulator mode and a ticker not in the default ten and not previously added, when `POST /api/watchlist {"ticker": "PYPL"}` is called, then the response is 200, a watchlist row is created, and the ticker is assigned a random seed price in [50, 300] | FR-4.6, FR-4.7 |
| AC-4.6 | S4-US4/2 | Given Massive mode and a ticker that does not resolve via lookup, when `POST /api/watchlist {"ticker": "ZZZZZNOTREAL"}` is called, then the response is 400 with body `{"error": "..."}` and no watchlist row is created | FR-4.6, FR-4.9 |
| AC-4.6a | S4-US4/2a | Given Massive mode and the add-time lookup call is itself rate-limited, when `POST /api/watchlist {"ticker": "AAPL"}` is called, then the response is 400 with body `{"error": "..."}` (the same shape as AC-4.6's unresolvable-symbol case) and no watchlist row is created | FR-4.9a |
| AC-4.7 | S4-US4/3 | Given the ticker is already on the caller's watchlist (any mode), when `POST /api/watchlist` is called again for it, then the response is 200, no duplicate row is created, and no call into the active backend's lookup function occurs | FR-4.8 |
| AC-4.8 | S4-US26/1 | Given `DELETE /api/watchlist/{ticker}` is called for a ticker not on the watchlist, when the request is processed, then the response is 404 with body `{"error": "Ticker '<ticker>' not found on watchlist"}`, equal to the `.message` of the `WatchlistNotFoundError` raised for that ticker | FR-4.10, FR-4.21 |
| AC-4.9 | S4-US26/2 | Given a ticker is on the watchlist and has an open position, when `DELETE /api/watchlist/{ticker}` is called, then the response is 200, the watchlist row is removed, and the position row, its quantity/avg_cost, and the next `GET /api/portfolio` total value are unchanged | FR-4.11, FR-4.12 |
| AC-4.10 | S4-US26/3 | Given watchlist and positions are independent, when a ticker's watchlist row is removed while its position remains open, then the market-data backend continues to include it in the polled/streamed ticker set | FR-4.12 |
| AC-4.11 | S4-US26/4 | Given a ticker is on the watchlist with no open position, when `DELETE /api/watchlist/{ticker}` is called, then the response is 200, the watchlist row is removed, and the active provider's `tracked_tickers()` no longer includes it | FR-4.11, FR-4.12 |
| AC-4.13 | S4-US4/4a | Given the app is built from `app/main.py`, when the three watchlist routes are requested (`POST /api/watchlist`, `GET /api/watchlist`, `DELETE /api/watchlist/{ticker}`), then none returns 404/405 for being unregistered, and `app/main.py` gained exactly one line, `app.include_router(watchlist_router)` | FR-4.17 |
| AC-4.14 | S4-US4/4b | Given the watchlist has rows for `MSFT` (added first) and `AAPL`, `GOOGL` (added later, same `added_at` tie broken by ticker), when `GET /api/watchlist` is called, then the response is 200 and the array lists `MSFT`, then `AAPL`, then `GOOGL`, one element per row | FR-4.18 |
| AC-4.15 | S4-US4/4c | Given `AAPL` is on the watchlist with a cached quote, when `GET /api/watchlist` is called, then its element is `{ticker, price, previous_price, timestamp, change_direction}` with the values of `cache.get("AAPL")`, and the same field names as the SSE payload | FR-4.19 |
| AC-4.16 | S4-US4/4d | Given `NEWCO` is on the watchlist and the cache has no quote for it, when `GET /api/watchlist` is called, then `NEWCO` is listed with `price`, `previous_price`, `timestamp` and `change_direction` all `null` | FR-4.19 |
| AC-4.17 | S4-US4/4e | Given `TSLA` has an open position and no watchlist row, when `GET /api/watchlist` is called, then `TSLA` is not in the array; and after the call no row, tracked-ticker set or cache entry has changed | FR-4.20 |
| AC-4.18 | S4-US26/5 | Given `DELETE /api/watchlist/NOTONLIST` returns 404, when the response body is compared with the `.message` of the `WatchlistNotFoundError` raised by `remove_ticker("default", "NOTONLIST")`, then the body equals `{"error": exc.message}` and `exc.message == "Ticker 'NOTONLIST' not found on watchlist"` | FR-4.21 |

## 5. Edge cases

| ID | Category | Condition | Expected behaviour | Source |
|---|---|---|---|---|
| EC-4.1 | Error state | Massive scheduled poll call is rate-limited | Skip that cycle, retry on next scheduled poll, no error surfaced to any client | FR-4.5; PRD EC-9 (resolved 2026-10-09) |
| EC-4.1a | Error state | Massive add-time lookup call (`POST /api/watchlist`) is rate-limited | 400 `{"error": "..."}`, no row written — same response shape as EC-4.2's unresolvable-symbol case, not a distinct retryable response. Deliberately different from EC-4.1's scheduled-poll rate-limit handling (skip-and-retry-silently): a user-initiated add gets immediate feedback, invisible background polling does not — not a conflict, a confirmed split by trigger type | FR-4.9a (Q1 resolved 2026-10-09) |
| EC-4.2 | Input validation | Massive mode: ticker does not resolve via lookup | 400 `{"error": "..."}`, no row written | FR-4.9; PRD EC-8 |
| EC-4.3 | Boundary/idempotency | `POST /api/watchlist` for a ticker already on the watchlist | 200 idempotent no-op, no duplicate row, no lookup call made (any mode) | FR-4.8; PRD EC-6 |
| EC-4.4 | Boundary | `DELETE /api/watchlist/{ticker}` for a ticker not on the watchlist | 404 with body `{"error": exc.message}` | FR-4.10; PRD FR-34 |
| EC-4.5 | Data integrity | Remove a watchlist ticker that has an open position | Position, its streaming, and portfolio totals unaffected; only the watchlist row is removed | FR-4.11, FR-4.12; PRD EC-7 |
| EC-4.6 | Input validation | `POST /api/watchlist` with empty-string or whitespace-only ticker | 400 `{"error": "..."}` — see A4 | A4 |
| EC-4.7 | Input validation | Ticker string containing lowercase letters (e.g. `"aapl"`) | Normalized to uppercase before all checks/storage — see D2 | D2 |
| EC-4.8 | Concurrency | Two near-simultaneous `POST /api/watchlist` for the same new ticker | `UNIQUE(user_id, ticker)` constraint prevents a duplicate row; the losing request's insert raises a DB integrity error, which `add_ticker` MUST catch and treat as `"already_present"` (200), not a 500 | A5; US-35 schema |
| EC-4.9 | Startup | `MASSIVE_API_KEY` set but invalid/rejected by Massive's auth | Backend startup fails with a clear error; no fallback to the simulator | FR-4.15 (Q2 resolved 2026-10-09) |
| EC-4.10 | Empty state | `GET /api/watchlist` with no watchlist rows | 200 `[]` | FR-4.18 |
| EC-4.11 | Missing data | `GET /api/watchlist` for a watchlist ticker with no cached quote yet | Listed with the four quote fields `null` | FR-4.19 |
| EC-4.12 | Data integrity | `GET /api/watchlist` while a ticker is held only as a position | Position-only ticker is not listed | FR-4.20 |
| EC-4.13 | State change | Ticker removed via `DELETE /api/watchlist/{ticker}`, then `GET /api/watchlist` | Removed ticker no longer appears | FR-4.18, FR-4.11 |

## 6. Test cases

| ID | Type | File | Input / steps | Expected | Covers |
|---|---|---|---|---|---|
| TC-4.1 | unit | `backend/market_data/massive/test_client.py` | `MassiveMarketDataProvider.__init__(api_key="x", tier="free", cache=cache)`; env `MASSIVE_API_KEY="x"` at backend startup | Sprint 1's `get_market_data_provider()` factory returns the Massive provider, not the simulator | FR-4.1, AC-4.1 |
| TC-4.21 | unit | `backend/tests/test_market_data_factory.py` | Set env `MASSIVE_API_KEY="x"`; construct a `PriceCache()` instance `cache`; call `get_market_data_provider(cache)` (mock `MassiveMarketDataProvider.__init__`/`_check_auth` so no real network call is made) | Returns an instance of `MassiveMarketDataProvider`, not `SimulatorMarketDataProvider` and not a stub/`NotImplementedProvider`; the mocked constructor was called with `cache=cache` (the identical instance) | FR-4.16, AC-4.12 |
| TC-4.2 | unit | `backend/market_data/massive/test_client.py` | Construct the provider, then call `.track("AAPL")`, `.track("GOOGL")`, `.track("MSFT")`, `.track("TSLA")` so `tracked_tickers() == {"AAPL","GOOGL","MSFT","TSLA"}` (3 watchlist + 1 position-only); run one poll cycle (`_poll_once`) with a mocked Massive HTTP client | Mocked HTTP client is called with all 4 tickers in one request (or batched requests covering all 4) | FR-4.2, FR-4.12, AC-4.2 |
| TC-4.3 | unit | `backend/market_data/massive/test_client.py` | Mocked Massive HTTP client raises/returns a 429 rate-limit response for a poll cycle | `cache` unchanged after the cycle; no exception raised out of `_poll_once` (or the background loop's cycle handler calling it) | FR-4.5, AC-4.3, EC-4.1 |
| TC-4.4 | unit | `backend/market_data/massive/test_client.py` | Mocked Massive HTTP client returns a valid quote for `AAPL`: price=191.20, prior cache value=190.00 | `cache.get("AAPL")` is a `PriceQuote` instance (per US-36) with `.ticker == "AAPL"`, `.price == 191.20`, `.previous_price == 190.00`, `.timestamp` an ISO-8601 string, `.change_direction == "up"` — asserted field-by-field (or via `dataclasses.asdict(cache.get("AAPL")) == {"ticker": "AAPL", "price": 191.20, "previous_price": 190.00, "timestamp": <iso>, "change_direction": "up"}`), not compared directly to a dict literal | FR-4.3, FR-4.4, AC-4.4 |
| TC-4.5 | integration | `backend/watchlist/test_service.py` | `add_ticker("default", "PYPL")` with simulator backend active, `PYPL` not previously present | Returns `WatchlistResult("added", "PYPL")`; a `watchlist` row exists for `(default, PYPL)`; `PYPL`'s simulator seed price is in `[50, 300]` | FR-4.6, FR-4.7, AC-4.5 |
| TC-4.6 | integration | `backend/watchlist/test_service.py` | `add_ticker("default", "ZZZZZNOTREAL")` with Massive backend active, mocked `lookup()` returning `QuoteResult(resolved=False)` | Raises `WatchlistError`; no `watchlist` row created for `(default, "ZZZZZNOTREAL")` | FR-4.9, AC-4.6, EC-4.2 |
| TC-4.7 | integration | `backend/watchlist/test_routes.py` | `POST /api/watchlist {"ticker":"ZZZZZNOTREAL"}` with Massive backend active and mocked unresolved lookup | HTTP 400, body `{"error": "..."}` | FR-4.9, FR-4.13, AC-4.6 |
| TC-4.7a | integration | `backend/watchlist/test_routes.py` | `POST /api/watchlist {"ticker":"AAPL"}` with Massive backend active and mocked `lookup()` raising `RateLimited` | HTTP 400, body `{"error": "..."}` (same shape as TC-4.7), no watchlist row created | FR-4.9a, AC-4.6a, EC-4.1a |
| TC-4.8 | integration | `backend/watchlist/test_service.py` | Seed `watchlist` with `(default, "AAPL")`; call `add_ticker("default", "AAPL")` again, with a Massive `lookup` mock that asserts it is never called | Returns `WatchlistResult("already_present", "AAPL")`; no second row; mock `lookup` call count == 0 | FR-4.8, AC-4.7, EC-4.3 |
| TC-4.9 | integration | `backend/watchlist/test_routes.py` | `DELETE /api/watchlist/NOTONLIST` where `NOTONLIST` has no row in `watchlist` for `default` | HTTP 404, body `{"error": "Ticker 'NOTONLIST' not found on watchlist"}` | FR-4.10, FR-4.21, AC-4.8, EC-4.4 |
| TC-4.10 | integration | `backend/watchlist/test_service.py` | Seed `watchlist` and `positions` both with `(default, "AAPL")`; call `remove_ticker("default", "AAPL")`; then query `positions` and `GET /api/portfolio` total value | `watchlist` row for `AAPL` is gone; `positions` row for `AAPL` and its `quantity`/`avg_cost` are unchanged; portfolio total value unchanged | FR-4.11, AC-4.9, EC-4.5 |
| TC-4.11 | integration | `backend/watchlist/test_service.py` | `positions` has a row for `AAPL`; `watchlist` has no row for `AAPL` (simulating a prior `remove_ticker("default", "AAPL")` call where the position check correctly skipped `untrack`); call the active provider's `tracked_tickers()` | Returned set still includes `AAPL` | FR-4.12, AC-4.10 |
| TC-4.12 | unit | `backend/watchlist/test_service.py` | `add_ticker("default", "")` and `add_ticker("default", "   ")` | Both raise `WatchlistError`; no row created | EC-4.6 |
| TC-4.13 | unit | `backend/watchlist/test_service.py` | `add_ticker("default", "aapl")` with no existing `(default,"AAPL")` row | Row stored with `ticker="AAPL"` (uppercased) | EC-4.7 |
| TC-4.14 | integration | `backend/watchlist/test_service.py` | Issue two concurrent `add_ticker("default", "NEWCO")` calls (e.g. via `asyncio.gather`) against a fresh DB | Exactly one `watchlist` row for `(default, "NEWCO")` exists afterward; both calls return without raising an unhandled DB-integrity exception | EC-4.8 |
| TC-4.15 | unit | `backend/watchlist/test_service.py` | Import `watchlist.service` directly (no FastAPI app/HTTP client) and call `add_ticker("default", "PYPL")` and `remove_ticker("default", "PYPL")` as plain async function calls | Both calls succeed and return `WatchlistResult` without going through any HTTP route — confirming the functions are callable independently of the HTTP layer, as Sprint 7 will need | FR-4.14 |
| TC-4.16 | unit | `backend/market_data/massive/test_client.py` | At startup, construct `MassiveMarketDataProvider` with `api_key="bad-key"` and a mocked HTTP client whose auth check returns an auth-rejection (401/403) response, then call `.start()` | `.start()` raises `InvalidApiKey` (via its internal `_check_auth()` call); the startup sequence lets this propagate and the backend process fails to start (does not fall back to the simulator and does not begin polling) | FR-4.15, AC-4.1a, EC-4.9 |
| TC-4.17 | integration | `backend/watchlist/test_routes.py` | Seed `watchlist` with `(default, "AAPL")` and no `positions` row for `AAPL`; call `provider.track("AAPL")` first so it is tracked; then `DELETE /api/watchlist/AAPL` | HTTP 200, body `{"ticker": "AAPL", "status": "removed"}`; `watchlist` row for `AAPL` is gone; `provider.tracked_tickers()` no longer contains `"AAPL"` | FR-4.11, FR-4.12, AC-4.11 |
| TC-4.18 | unit | `backend/market_data/massive/test_client.py` | Construct the provider with `cache` pre-populated via `cache.set("AAPL", <PriceQuote>)`; call `provider.get_price("AAPL")` directly | Returns the same `PriceQuote` instance/value as `cache.get("AAPL")`, confirming `get_price` is a direct passthrough | FR-4.4, ADR-007 |
| TC-4.19 | unit | `backend/market_data/massive/test_client.py` | Construct the provider, call `.start()` with a mocked HTTP client (auth succeeds), then call `.stop()` directly | `.stop()` returns without raising; the background poll-loop task is cancelled/awaited (assert the task is done/cancelled, or that no further `_poll_once` calls occur after `stop()` returns) | FR-4.4, ADR-007 |
| TC-4.20 | unit | `backend/market_data/massive/test_client.py` | Construct the provider with `tracked_tickers() == {"AAPL", "MSFT"}`; call `provider.untrack("AAPL")` directly (no position check — this test exercises the method itself, not `remove_ticker`) | `provider.tracked_tickers() == {"MSFT"}`; `untrack` performs no DB/position check of its own | FR-4.4, ADR-007 |
| TC-4.22 | integration | `backend/tests/test_watchlist_registration.py` | Build the app from `app/main.py`; request `GET /api/watchlist`, `POST /api/watchlist` with body `{"ticker":"AAPL"}` (AAPL is seeded, so the idempotent duplicate) and `DELETE /api/watchlist/NOTONLIST`; also grep `app/main.py` for `include_router(watchlist_router)` | GET returns 200 and a JSON array; POST returns 200 with a `status` key; DELETE returns 404 with body exactly `{"error": "Ticker 'NOTONLIST' not found on watchlist"}` and NOT FastAPI's default `{"detail": "Not Found"}` (so each result can only come from the registered handler); the include line appears exactly once | FR-4.17, AC-4.13 |
| TC-4.23 | integration | `backend/watchlist/test_routes.py` | Insert rows `MSFT` (earlier `added_at`), then `AAPL` and `GOOGL` (same later `added_at`); `GET /api/watchlist` | 200; tickers in order `MSFT`, `AAPL`, `GOOGL`; exactly 3 elements | FR-4.18, AC-4.14 |
| TC-4.24 | integration | `backend/watchlist/test_routes.py` | Cache holds a `PriceQuote` for `AAPL`; `GET /api/watchlist` | `AAPL` element has exactly the keys `ticker, price, previous_price, timestamp, change_direction` with the cache values | FR-4.19, AC-4.15 |
| TC-4.25 | integration | `backend/watchlist/test_routes.py` | `NEWCO` on watchlist, cache has no `NEWCO`; `GET /api/watchlist` | `NEWCO` listed, the four quote fields are `null` | FR-4.19, AC-4.16, EC-4.11 |
| TC-4.26 | integration | `backend/watchlist/test_routes.py` | `positions` row for `TSLA`, no watchlist row; snapshot `watchlist` rows, provider `tracked_tickers()` and cache; `GET /api/watchlist`; compare | `TSLA` absent; rows, tracked set and cache unchanged | FR-4.20, AC-4.17, EC-4.12 |
| TC-4.27 | integration | `backend/watchlist/test_routes.py` | Empty `watchlist` table; `GET /api/watchlist` | 200, body `[]` | FR-4.18, EC-4.10 |
| TC-4.28 | integration | `backend/watchlist/test_routes.py` | Watchlist has `AAPL`; `DELETE /api/watchlist/AAPL`; `GET /api/watchlist` | `AAPL` absent from the array | FR-4.18, EC-4.13 |
| TC-4.29 | integration | `backend/watchlist/test_routes.py` | `DELETE /api/watchlist/NOTONLIST`; separately call `remove_ticker("default","NOTONLIST")` and catch `exc` | Response JSON `== {"error": exc.message}`; `exc.message == "Ticker 'NOTONLIST' not found on watchlist"` and equals `NOT_FOUND_MESSAGE.format(ticker="NOTONLIST")` | FR-4.21, AC-4.18 |

## 7. Constitution and non-functional checks

| Principle / NFR | How this sprint meets it | Verified by |
|---|---|---|
| II. One Shared Validation Path | `add_ticker`/`remove_ticker` in `backend/watchlist/service.py` are the single functions both the HTTP routes and (in Sprint 7) the chat backend call; no second copy of watchlist validation logic is written | TC-4.5-TC-4.11, TC-4.17, TC-4.29; review check against Sprint 7's spec when written |
| IV. Data Integrity Over Features | Watchlist remove touches only the `watchlist` table; `positions`/`trades`/`portfolio_snapshots` are never written by this sprint's code | TC-4.10 |
| V. Single-User Simplicity by Design | All watchlist functions take `user_id` as a parameter but routes always pass the hardcoded `"default"`; no auth/session code added | review check |
| ADR-007 / Technical Constraints (market-data abstraction) | `MassiveMarketDataProvider` implements all six of Sprint 1's `MarketDataProvider` Protocol methods (`start`, `stop`, `get_price`, `tracked_tickers`, `track`, `untrack`) directly — not a parallel callback/polling API — so no downstream code (SSE stream, chat context) changes when the backend swaps from simulator to Massive; `backend/market_data/factory.py`'s Massive branch is wired to construct it with Sprint 2's exact `cache: PriceCache` factory signature, replacing the placeholder | TC-4.1 (`start`, via factory selection), TC-4.21 (factory wiring), TC-4.2 (`track`, `tracked_tickers`), TC-4.16 (`start`), TC-4.18 (`get_price`, direct call), TC-4.19 (`stop`, direct call), TC-4.20 (`untrack`, direct call) — all six Protocol methods are each exercised by a direct call to the method named |
| VI. Test-Gated Delivery | This sprint's pytest suite (`test_client.py`, `test_service.py`, `test_routes.py`) covers the Massive provider's Protocol conformance, the watchlist add/remove shared-validation path, and all specified edge cases before being considered done | TC-4.1–TC-4.29 |
| NFR-1 (streaming cadence, ~500ms) | Not directly owned by this sprint — Massive's own cadence is governed by FR-4.2's tier-based poll interval (15s free / 2-15s paid), which is slower than the SSE push cadence Sprint 2 owns; the cache write frequency here is the external-API-bound ceiling, not the SSE push rate | Not applicable to this sprint beyond FR-4.2; see §8 |

## 8. Out of scope

- Sprint 1's `MarketDataProvider` Protocol and `PriceCache` implementation themselves (defined and owned by Sprint 1; this sprint only conforms to them, per D1).
- Sprint 2's simulator implementation and SSE streaming endpoint (Sprint 2; this sprint depends on Sprint 2 for the factory signature, corrected 2026-10-09, but does not alter or own the simulator/SSE code itself).
- Sprint 7's AI chat backend calling `add_ticker`/`remove_ticker` and mapping their results/exceptions into the chat response envelope's `watchlist_changes_applied`/`errors[]` fields — Sprint 7 (this spec pins the signature it will cite).
- Frontend watchlist add/remove UI (Sprint 5, confirmed by the user 2026-10-10).
- Any edit to `app/main.py` other than the single `app.include_router(watchlist_router)` line (Sprint 2 owns the rest of the file; Sprint 3 adds its own separate include line). The router is defined in `backend/watchlist/routes.py`.
- Massive API credential acquisition, pricing tiers beyond the 15s-free/2-15s-paid cadence already specified, and any Massive-specific config beyond `MASSIVE_API_KEY` and a tier setting — PRD §8/§11 Open Questions, not this sprint.

## 9. Open items

- **A1** ASSUMPTION: FR-4.5's "skip cycle, retry next poll, no error surfaced" (resolved for scheduled polling per the sprint plan's EC-9 resolution) applies to the full poll cycle as a unit — a partial rate-limit on some tickers in a batched call is treated the same as a full-cycle skip for simplicity — because the PRD/sprint plan resolution does not distinguish partial vs. full rate-limiting; if wrong, per-ticker partial-skip logic would need to be added.
- **A2** ASSUMPTION: the watchlist service functions live in `backend/watchlist/service.py` as plain async functions (not a class) taking `user_id` and `ticker` as positional args, matching the chat backend's expected calling convention — because no existing code or Sprint 1 interface dictates module layout inside `backend/watchlist/**`; if wrong, Sprint 7's spec cites whatever Sprint 4's actual implementation exposes (per `writing-sprint-specs`' D-rule, the engineer follows the real code).
- **A3** ASSUMPTION: Sprint 7's chat backend maps `WatchlistError`/`WatchlistNotFoundError` to entries in the chat response envelope's `errors[]` array (type `"watchlist"`) rather than this sprint defining that mapping — because the chat envelope and its error-type taxonomy belong to Sprint 7, not this sprint's `**Touches:**`; if wrong (e.g. Sprint 7 needs a different exception contract from this module), Sprint 7's spec raises it as its own gap against this module's signature.
- **A4** ASSUMPTION: an empty or whitespace-only `ticker` in `POST /api/watchlist` is rejected with 400 `{"error": "..."}` before any backend validation — because the PRD does not name this specific input but FR-35's uniform-error convention implies malformed input gets the same treatment as any other invalid ticker; if wrong, a more permissive behavior (e.g. 422) would be substituted.
- **A5** ASSUMPTION: a `UNIQUE(user_id, ticker)` constraint violation raised by a concurrent duplicate insert is caught by `add_ticker` and converted to the normal `"already_present"` 200 result, not propagated as a 500 — because PRD FR-5's idempotent-200 intent extends naturally to the race case and the constitution's Principle IV (no inconsistent state) disfavors a 500 on a benign race; if wrong, the DB-level race is instead surfaced as a 409/500 and the frontend/chat caller handle a retry.
- **D1** DECISION: this spec conforms `MassiveMarketDataProvider` to Sprint 1's actual, now-written `MarketDataProvider` Protocol (§3.4 of `planning/specs/sprint-1.md`: `start()`, `stop()`, `get_price(ticker)`, `tracked_tickers()`, `track(ticker)`, `untrack(ticker)`) and `PriceCache` contract (`get`, `get_all`, `set`, `tickers`) — not a provisional/illustrative shape — per `writing-sprint-specs`' rule that facts about existing/sibling code are not product Gaps.
- **A6** ASSUMPTION: the Massive tier is resolved from an env var `MASSIVE_TIER` (defaulting to `"free"` when unset), read inside `factory.py`'s Massive branch at the same startup moment the key is checked — because no PRD/sprint-plan source names a config mechanism for selecting among the paid tiers (PRD §8/§11 Open Questions explicitly defer Massive tier/pricing config); if wrong, the engineer substitutes whatever tier-config mechanism the user specifies, with no effect on FR-4.16/AC-4.12 beyond the source of the `tier` string passed into the constructor.
- **D2** DECISION: watchlist tickers are normalized to uppercase (and trimmed) before all comparison, storage, and backend-call steps, so `"aapl"` and `"AAPL"` are treated as the same entry — internal engineering convenience consistent with real-world ticker conventions; no PRD text specifies case handling, so this is engineering-layer, not a product Gap.
- **D3** DECISION (2026-10-10, user): router registration is one line in `app/main.py`, `app.include_router(watchlist_router)`, the same exception Sprint 3 got (S3-F7). Sprint 3 and Sprint 4 each add their own separate include line and never edit the same line; per the `planning/sprint.md` parallelism note their Touches intersect, so the scheduler never co-schedules them. Adds FR-4.17, AC-4.13, TC-4.22.
- **D4** DECISION (2026-10-10, user): `GET /api/watchlist` is pinned: 200 JSON array, ordered by `added_at` then ticker, one element per `default` watchlist row, `{ticker, price, previous_price, timestamp, change_direction}` from the shared price cache with `null` quote fields when uncached, position-only tickers not listed, read-only. Adds FR-4.18-FR-4.20, AC-4.14-AC-4.17, EC-4.10-EC-4.13, TC-4.23-TC-4.28. The service helper name `list_watchlist(user_id, cache)` is an engineering choice.
- **D5** DECISION (2026-10-10, user): `WatchlistNotFoundError(ticker)` carries `.message` = `Ticker '<ticker>' not found on watchlist`, built once from the module constant `NOT_FOUND_MESSAGE`; the DELETE route returns `404 {"error": exc.message}`; Sprint 7's chat executor reuses `exc.message`. Amends FR-4.10, AC-4.8, TC-4.9; adds FR-4.21, AC-4.18, TC-4.29.
- **D6** DECISION (user-approved, 2026-10-14, Sprint 4 implement dispatch) Every `backend.X` import path in this spec is amended to the backend-root form `X` (`market_data.cache`, `market_data.massive.client`, `watchlist.service`). Reason: the repo imports from the `backend/` root (as `db`, `market_data`, `trading`); a `backend.` prefix loads duplicate module copies, breaking the shared `PriceCache` singleton and the shared validation path (Constitution II). Mirrors Sprint 3 D10. File paths such as `backend/watchlist/service.py` are filesystem locations and are unchanged. Sprint 7 TC-7.44 and §3 amended to match.

## 10. Coverage

OK
