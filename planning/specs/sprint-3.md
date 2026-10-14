# Spec: Sprint 3 — Portfolio & Trading Engine

**Track:** default  **Stories:** US-6, US-7, US-8, US-9, US-10  **Status:** ready
**Sources:** `planning/product-req-document(PRD).md` §5 (EP-2), §6 (FR-6..FR-14, FR-35), §6 Edge Cases (EC-1..EC-5), §7 (NFR-4, NFR-6); `planning/sprint.md` Sprint 3; `agent-docs/idea.md` §7, §8, §9; constitution v1.0.0
**Depends on:** Sprint 2 (shared `PriceCache` and `MarketDataProvider.get_price(ticker) -> PriceQuote | None` as the fill-price source, both exposed on `app.state`; simulator keeps every tracked ticker's quote in the cache) and Sprint 1 (US-35 schema: `users_profile` keyed on `id` (seeded `id='default'`), `positions`/`trades`/`portfolio_snapshots` keyed on `user_id="default"`, REAL quantities/avg_cost; US-36 `PriceQuote` 5-field shape)
**Touches:** `backend/portfolio/**`, `backend/trading/**`, `app/main.py` (exactly one line: `app.include_router(portfolio_router)` — user-approved 2026-10-09 as the only exception to Sprint 2's main.py ownership, S3-F7; TC files land in `backend/tests/**` per the Sprint 1/2 convention — test coverage is required by Constitution Principle VI even though `backend/tests/**` is not listed in Touches)

<!-- Status is "ready" only when section 9 has no open Q or C. -->

## 1. User scenarios

**Primary flow (US-6 — the trader, instant market orders).** The trader opens the app, sees live prices streaming (Sprint 2), and types `AAPL`, `10`, and presses Buy in the trade bar. `POST /api/portfolio/trade` fills instantly at AAPL's current cached price — no fees, no confirmation dialog. The response returns the executed trade; their cash drops by exactly `quantity × fill_price`, a position row for AAPL appears (or grows) with the correct weighted average cost, one trade-history row is appended, and a portfolio snapshot is written — all in one atomic commit, so what the trader sees next in the header, positions table, and P&L chart is a fully consistent portfolio. A Sell works the same way in reverse: cash credited, position shrinks or disappears, `avg_cost` of what remains unchanged.

**Alternate flow (US-8 — blocked, honest failures).** The trader tries to sell 15 shares of a ticker they hold 10 of, or buy $12,500 worth with $10,000 cash. The request is rejected with HTTP 400 and a uniform `{"error": "..."}` body — no money moves, no position changes, no trade-history row. The rejection comes from the same single validation function a future AI trade (Sprint 7) will pass through, so the error the trader sees in the trade bar is byte-identical to the one an AI-proposed invalid trade will get later. When the trader sells exactly the shares they hold, the trade succeeds and the position row is deleted (not zeroed); buying again later creates a fresh row with a fresh cost basis.

**Alternate flow (US-9/US-10 — history and trust).** While the trader practices, a background task writes a portfolio-value snapshot every 30 seconds and every trade writes one immediately, so the later P&L chart (Sprint 6) has an unpruned, continuously growing series. After every trade — including rejected ones — the database is exactly consistent: either the whole trade happened or none of it did; a restart never shows a half-applied trade (full restart proof is Sprint 10).

## 2. Functional requirements

| ID | Requirement | Source |
|---|---|---|
| FR-3.1 | `POST /api/portfolio/trade` MUST execute market orders only, accepting the body `{ticker, quantity, side}` with `side` in `buy`/`sell`, filling instantly at the ticker's current cached price, with no fees and no confirmation step | PRD FR-6; US-6/1 |
| FR-3.1b | `GET /api/portfolio` MUST return current positions, cash balance, total portfolio value, and unrealized P&L per position (`(current_price - avg_cost) * quantity`) | PRD FR-12; US-6/4 |
| FR-3.2 | On a buy into an existing position, `avg_cost` MUST be recalculated as `(old_avg_cost * old_qty + fill_price * buy_qty) / (old_qty + buy_qty)`; a buy with no existing position MUST set `avg_cost` to the fill price directly | PRD FR-8; US-7/1-2 |
| FR-3.3 | On a sell, the remaining position's `avg_cost` MUST remain unchanged | PRD FR-9; US-7/3 |
| FR-3.4 | The system MUST reject short selling: a sell whose `quantity` exceeds the held `quantity` returns 400 with `{"error": ...}`, identically for trade-bar and (future) LLM-issued trades | PRD FR-7; US-8/1 |
| FR-3.5 | A validation failure on `POST /api/portfolio/trade` (insufficient cash, over-sell, unknown ticker) MUST return 400 with `{"error": "..."}` and produce no partial state change | PRD FR-14; US-8/3 |
| FR-3.6 | All validation failures MUST use the uniform `{"error": "..."}` body, reusing identical validation/error text between the trade bar and AI responses (the text SHALL come from the single shared validation module, never from per-caller copies) | PRD FR-35; US-8/1 |
| FR-3.7 | The no-short-sell and no-overspend rules MUST be built as ONE reusable function/module, invoked identically by the manual endpoint now and by any future AI-initiated trade path — never duplicated per caller | Constitution Principle II; US-8/4 |
| FR-3.8 | `GET /api/portfolio/history` MUST return `portfolio_snapshots`; the backend MUST write a snapshot every 30 seconds via a background task and immediately after every trade, with no pruning/retention (unbounded append-only growth accepted); each snapshot's `total_value` MUST equal the same cash + Σ(current_price × quantity) valuation that `GET /api/portfolio` reports | PRD FR-13, NFR-6; PRD FR-12; US-9/1-3 |
| FR-3.9 | Each trade execution (cash debit/credit, position upsert/delete, trade-history append, snapshot write) MUST commit as a single atomic DB transaction — no partially applied trade is observable | Constitution Principle IV; US-8/5, US-10/1-2 |
| FR-3.10 | When a sell brings `quantity` to 0 (within float dust: `|held - sold| <= 1e-9` shares, in either direction; amended 2026-10-14, D12), the `positions` row MUST be deleted (not zeroed); a later buy MUST perform a fresh `INSERT` | PRD FR-10; US-8/2 |
| FR-3.11 | A buy with exactly enough cash MUST succeed and leave `cash_balance` == 0.0; cash MUST never go negative | PRD EC-2; US-6/2 |
| FR-3.12 | Fractional-share quantities MUST be accepted in trade requests; all portfolio math MUST use REAL values without rounding | PRD EC-4; US-6/3; US-35 schema (`quantity`/`avg_cost` REAL) |
| FR-3.13 | A trade for a ticker with no current cached quote MUST be rejected with 400 `{"error": "..."}` (unknown ticker) and no state change | PRD FR-14 (unknown ticker); US-8/3 |
| FR-3.14 | Every successful trade MUST append exactly one `trades` row (`user_id="default"`, ticker, side, quantity, price = fill price, executed_at) | PRD NFR-4 (trade-history append); idea.md §7 |
| FR-3.15 | A trade request with `side` other than `buy`/`sell`, or `quantity` not greater than 0, MUST be rejected with 400 `{"error": "..."}` and no state change | PRD FR-6 (input contract: `{ticker, quantity, side}`); A6 |
| FR-3.16 | When `validate_trade` fails, `execute_trade` MUST roll back and raise `TradeRejectedError` whose `.message` attribute is exactly the string `validate_trade` returned (one of the A3/A6 constants, unmodified); any other exception MUST roll back and propagate unwrapped, never as `TradeRejectedError` | US-8/6; user decision 2026-10-10 (D9); Constitution Principle II |
| FR-3.17 | `TradeRejectedError` MUST be defined in exactly one place, `backend/trading/validation.py`, importable by later callers (Sprint 7's chat executor) as exactly `from trading.validation import TradeRejectedError`; `POST /api/portfolio/trade` MUST catch it and return 400 `{"error": exc.message}`, leaving the route's responses (200, 400, 500) unchanged | US-8/6; user decision 2026-10-10 (D9); FR-3.6, FR-3.7 |

**Non-functional requirements**

| ID | Requirement | Source |
|---|---|---|
| NFR-3.4 | The backend MUST NOT prune or expire `portfolio_snapshots` or `trades` rows automatically; unbounded append-only growth is accepted for v1 | PRD NFR-6 |
| NFR-3.5 | This sprint covers DB-commit atomicity only; the full container-restart durability check (bind-mounted SQLite survives a restart) is explicitly deferred to Sprint 10 (US-33) | PRD NFR-4; narrowed per user decision 2026-10-09; US-10/3 |

**Success criteria:**
- A fresh seed portfolio reports `cash_balance: 10000.0`, `positions: []`, `total_value: 10000.0` via `GET /api/portfolio`.
- Buying 10 AAPL at the displayed cached price debits exactly `10 × price`, creates the position with `avg_cost = price`, appends one trade row and one post-trade snapshot whose value equals the portfolio total — all in one commit, with no half-applied state observable at any point.
- `avg_cost` math matches the weighted-average formula exactly, and a sell leaves it unchanged; a full sell deletes the row and the next buy re-INSERTs it.
- Over-sell, over-spend, and unknown-ticker requests each return HTTP 400 with the uniform `{"error": "..."}` body emitted by the single shared validation function — the identical path and text an AI-proposed trade will use in Sprint 7.
- `GET /api/portfolio/history` grows by one snapshot per 30 seconds plus one per trade, ordered chronologically, with nothing ever pruned.

## 3. Interfaces and data

### 3.1 `POST /api/portfolio/trade` — request and response

Request body (JSON): `{"ticker": "AAPL", "quantity": 10, "side": "buy"}`. The parse layer is deliberately UNCONSTRAINED (D8): `ticker` and `side` arrive as raw `str`, `quantity` as a plain `float` (integers coerced only — FR-3.12). No strict Pydantic request model (`side: Literal['buy','sell']`, `quantity: Field(gt=0)`) is allowed: strict schema constraints would make FastAPI reject with 422 `{"detail": ...}` and bypass the pinned A6/A3 400 messages. ALL semantic validation of `side` and `quantity` therefore flows through `validate_trade` (§3.4) — the single source of the pinned 400 error bodies (FR-3.6, FR-3.7, FR-3.15, A6, D8). A `quantity` that is MISSING (field absent) or NON-NUMERIC (a value that cannot be coerced to a number) is likewise NOT a framework 422 (S3-F10, user decision 2026-10-09): the unconstrained parse maps it to a non-positive quantity before `validate_trade` is called, so the single `quantity <= 0` rule (step 2 of §3.4) returns the pinned A6 message `{"error": "Quantity must be greater than 0"}` — the uniform 400 `{"error"}` body remains the ONLY rejection shape for any invalid input, and no new pinned string exists (verified at route level by TC-3.31).

Successful response, HTTP 200 — the executed-trade record (A5, mirroring idea.md §9's `trades_executed` element shape plus `executed_at`):

```json
{"ticker": "AAPL", "side": "buy", "quantity": 10.0, "price": 190.0, "executed_at": "2026-10-09T12:00:00.000Z"}
```

Validation-failure response, HTTP 400 — the uniform error body (FR-3.6), `error` the only key:

```json
{"error": "Insufficient cash: requires $12,500.00, have $10,000.00"}
```

The literal error strings are pinned in A3/A6 and exist as constants inside `backend/trading/validation.py` only (FR-3.7, TC-3.8). Route-level and integration tests MUST import those constants from `trading.validation` and compare programmatically (S3-F4); any A3/A6 literal appearing in a test's `Expected` column in this spec is documentation only — never re-typed verbatim into test code.

### 3.2 `GET /api/portfolio` — response shape

HTTP 200 (A4; `positions` sorted alphabetically by ticker; `current_price` = latest cached quote; `unrealized_pnl` = `(current_price − avg_cost) × quantity`):

```json
{
  "cash_balance": 8100.0,
  "total_value": 10000.0,
  "positions": [
    {"ticker": "AAPL", "quantity": 10.0, "avg_cost": 190.0,
     "current_price": 190.0, "unrealized_pnl": 0.0}
  ]
}
```

`total_value` = `cash_balance` + Σ(`quantity × current_price`) over positions (FR-3.1b, PRD FR-12; computed by the one shared valuation function, D5). Empty portfolio: `"positions": []`, `total_value == cash_balance` (EC-3.16).

### 3.3 `GET /api/portfolio/history` — response shape

HTTP 200 (A4): a JSON array of snapshots ordered ascending by `recorded_at` (oldest first, for the P&L chart):

```json
[{"total_value": 10000.0, "recorded_at": "2026-10-09T11:59:30.000Z"}, ...]
```

Empty when no snapshot exists yet (EC-3.15).

### 3.4 The shared validation function — `backend/trading/validation.py` (Constitution Principle II, load-bearing)

```python
from typing import Literal
from dataclasses import dataclass

@dataclass(frozen=True)
class TradeIntent:
    ticker: str
    side: Literal["buy", "sell"]
    quantity: float

def validate_trade(
    intent: TradeIntent,
    positions: dict[str, float],   # ticker -> held quantity (absent/0 = no position)
    cash_balance: float,
    fill_price: float | None,      # None = no cached quote for the ticker
) -> str | None:
    """Returns None if the trade is valid, else the exact {"error": ...}
    message string (one of the A3 constants). This is THE single implementation
    of the no-short-sell, no-overspend, unknown-ticker, non-positive-quantity
    and invalid-side rules (FR-3.4, FR-3.5, FR-3.13, FR-3.15)."""
```

Ordered semantics (D2 — pure function, no DB/cache access; the caller supplies state):
1. `intent.side` not in `{"buy", "sell"}` → `"Side must be 'buy' or 'sell'"`.
2. `intent.quantity <= 0` → `"Quantity must be greater than 0"`.
3. `fill_price is None` → `"Unknown ticker: <ticker>"` (FR-3.13).
4. buy: `cost = quantity × fill_price`; `cost > cash_balance` → `"Insufficient cash: requires $<cost>, have $<cash_balance>"` with money formatted `$`, thousands-comma, 2 decimals (matches idea.md §9's exemplar `"requires $12,500.00, have $3,200.00"`). `cost == cash_balance` is valid (FR-3.11 / EC-3.3).
5. sell: `held = positions.get(ticker, 0.0)`; `quantity > held` → `"Insufficient shares: cannot sell <qty> of <ticker>, only <held> held"` (quantities printed `str(float)`, e.g. `15.0`).

The manual route (Sprint 3) and the AI action executor (Sprint 7) both call `execute_trade`, and `execute_trade` calls `validate_trade`; both callers therefore reach `validate_trade` through `execute_trade`, and identical text falls out automatically (FR-3.6, FR-3.7).

### 3.5 The trade execution service — `backend/trading/service.py`

```python
def execute_trade(ticker: str, side: str, quantity: float, *,
                  provider: "MarketDataProvider",
                  connection: sqlite3.Connection) -> dict:
    """`side`/`quantity` arrive as raw `str`/`float` (integers coerced only) —
       NO Pydantic constraints at the parse layer, so any 400 for an invalid
       side/quantity comes from validate_trade, never a 422 schema rejection
       (D8, S3-F1). One sqlite3 connection; BEGIN IMMEDIATE (D3), then:
       read users_profile.cash_balance (id='default');  # users_profile keys
       # on `id` (US-35: `id TEXT PRIMARY KEY`, seeded `id='default'`), NOT
       # on `user_id` (S3-F2) — `user_id='default'` is used only for
       # positions / trades / portfolio_snapshots rows;
       read the positions row for `ticker`;
       fill_price = provider.get_price(ticker).price if quote else None;
       error = validate_trade(TradeIntent(...), {t: qty held}, cash, fill_price);
         if error: rollback, raise TradeRejectedError(error)  # D9;
       apply cash debit (buy) / credit (sell) of quantity × fill_price;
       buy: INSERT position or UPDATE (weighted avg_cost per FR-3.2);
       sell: UPDATE quantity (avg_cost unchanged, FR-3.3); if result == 0 DELETE the row (FR-3.10);
       append ONE trades row (FR-3.14);
       append ONE portfolio_snapshots row with total_value (post-trade snapshot, FR-3.8/3.9);
       COMMIT. Returns the executed-trade record (A5)."""
```

Typed rejection (D9, user decision 2026-10-10). `TradeRejectedError` is defined in exactly one place, `backend/trading/validation.py`, next to the A3/A6 constants, so Sprint 7's chat executor imports it from the same module as `validate_trade` (exact import path: `from trading.validation import TradeRejectedError`):

```python
class TradeRejectedError(Exception):
    message: str   # exactly the string validate_trade returned, unmodified

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message
```

On a `validate_trade` failure `execute_trade` rolls back and raises `TradeRejectedError(error)`; `.message` is byte-identical to the `validate_trade` return value (one of the A3/A6 constants). Any OTHER exception before COMMIT (DB error, IO error) → rollback, whole trade discarded, and the exception propagates UNWRAPPED (never converted to `TradeRejectedError`); the route maps it to 500 `{"error": "..."}` — no partial state (EC-3.12, Principle IV). The route catches `TradeRejectedError` and returns 400 `{"error": exc.message}` — the response is unchanged from §3.1. A caller can therefore tell a rejected trade (`TradeRejectedError`) from an unexpected error (anything else). Validation performed INSIDE the transaction so the read-validate-write is atomic (D3).

### 3.6 Snapshot background task and valuation — `backend/portfolio/snapshots.py`

```python
def compute_total_value(cash_balance: float, positions: list[dict],
                        get_price) -> float:
    """The ONE valuation function (D5) — cash + Σ(qty × current cached price).
    Shared by GET /api/portfolio and the snapshot writer, so the header total
    and the P&L chart never drift apart (FR-3.8)."""

async def run_snapshot_loop(interval_seconds: float = 30.0) -> None:
    """Every `interval_seconds`, compute total_value and append one
    portfolio_snapshots row. FastAPI/Starlette offer no router-level startup
    event, so the task is started LAZILY — once-guarded, from the first
    `/api/portfolio*` request in backend/portfolio/routes.py — and cancelled
    on shutdown via its task handle (D4; the only touch to app/main.py this
    sprint is the single app.include_router(portfolio_router) include line, S3-F7)."""
```

### 3.7 Data and state touched

- Tables read/written this sprint: `users_profile` (`cash_balance`), `positions`, `trades`, `portfolio_snapshots`. `users_profile` is keyed on `id` (US-35: `id TEXT PRIMARY KEY`, seeded `id='default'`) — cash reads/writes use `id='default'`, NOT `user_id` (S3-F2). `positions`, `trades` and `portfolio_snapshots` rows are keyed on `user_id="default"` (Constitution Principle V; NFR-10). `watchlist` and `chat_messages` are NOT read or written; `backend/stream/**` is NOT touched.
- Fill and valuation prices come from the Sprint 2 wiring: `app.state.market_data_provider.get_price(ticker)` (passthrough to the shared `PriceCache`, Sprint 1 §3.4 / Sprint 2 §3.4) — the same cache the SSE stream serves from.
- All timestamps (`executed_at`, `updated_at`, `recorded_at`) are ISO-8601 text, generated application-side (US-35 schema notes).
- `/api/portfolio/*` routes register under the existing FastAPI app via a SINGLE `app.include_router(portfolio_router)` call in `app/main.py` — exactly one line, the user-approved 2026-10-09 exception to Sprint 2's main.py ownership (S3-F7); the router itself is defined in `backend/portfolio/routes.py`.

## 4. Acceptance criteria

| ID | Refines | Given / When / Then | Covers |
|---|---|---|---|
| AC-3.1 | US-6/1 | Given the simulator is running with a cached price for AAPL, when a client sends `POST /api/portfolio/trade` `{ticker:"AAPL", quantity:10, side:"buy"}`, then the response is 200 with the executed-trade record whose `price` equals the current cached price, and cash is debited exactly `10 × price` with no fee and no confirmation step | FR-3.1 |
| AC-3.2 | US-6/2 | Given cash_balance 10000.0, when a client buys exactly enough to exhaust it (e.g. quantity 50 at a cached price of 200.0), then the trade succeeds and `cash_balance` equals 0.0 exactly | FR-3.11 |
| AC-3.3 | US-6/3 | Given a valid ticker with a cached price, when a client submits a fractional quantity (e.g. 0.5), then the trade succeeds and the position/trade rows hold the fractional value with no rounding | FR-3.12 |
| AC-3.4 | US-6/4 | Given at least one position and a running market-data provider, when a client calls `GET /api/portfolio`, then the response contains cash balance, total value, and per-position ticker/quantity/avg_cost/current_price/unrealized_pnl matching `(current_price − avg_cost) × quantity` | FR-3.1, FR-3.1b |
| AC-3.5 | US-7/1 | Given an existing position of 10 AAPL at avg_cost 190.0, when the client buys 10 more at a cached price of 210.0, then `avg_cost` becomes exactly `(190.0×10 + 210.0×10) / 20 == 200.0` | FR-3.2 |
| AC-3.6 | US-7/2 | Given no existing position for a ticker, when the client buys at a cached price of 190.0, then the new position's `avg_cost` equals the fill price (190.0) directly | FR-3.1, FR-3.2 |
| AC-3.7 | US-7/3 | Given a position bought at some avg_cost, when the client sells part of it, then the remaining position's `avg_cost` is bit-for-bit unchanged by the sell | FR-3.2, FR-3.3 |
| AC-3.8 | US-8/1 | Given a position of 10 AAPL, when the client sends a sell of 15 AAPL, then the response is 400 with `{"error": <shared-module over-sell message>}` — the identical message the shared validation function returns, which a future AI-initiated sell would also receive | FR-3.4, FR-3.6 |
| AC-3.9 | US-8/2 | Given a position of 10 AAPL, when the client sells exactly 10, then the trade succeeds and the position row is DELETED (not zeroed); a subsequent buy creates a fresh row whose avg_cost equals the new fill price — not the old basis | FR-3.10 |
| AC-3.10 | US-8/3 | Given an attempt that fails validation (insufficient cash, over-sell, or unknown ticker), when `POST /api/portfolio/trade` is called, then the response is 400 with `{"error": "..."}` and cash, positions, trades, and snapshots are all unchanged | FR-3.5, FR-3.13 |
| AC-3.11 | US-8/4 | Given the codebase after this sprint, when inspected, then the no-short-sell and no-overspend rules exist in exactly one reusable function/module reached by the manual endpoint's route via `execute_trade` (which calls `validate_trade`) — with no second, parallel copy of the rules anywhere | FR-3.7 |
| AC-3.12 | US-8/5 | Given a trade request, when it executes, then the cash change, position change, trade-history append, and snapshot write occur inside a single atomic DB transaction | FR-3.9 |
| AC-3.13 | US-9/1 | Given at least one recorded snapshot, when a client calls `GET /api/portfolio/history`, then it returns the snapshots as `[{total_value, recorded_at}, ...]` ordered earliest-first | FR-3.8 |
| AC-3.14 | US-9/2 | Given a running app (and a trade executed at least once), when 30 seconds elapse and a trade occurs, then snapshot rows exist both from the background task cadence and immediately after the trade | FR-3.8 |
| AC-3.15 | US-9/3 | Given a long-running session, when snapshot rows accumulate, then none are pruned, expired, or deleted — growth is unbounded and accepted | FR-3.8, NFR-3.4 |
| AC-3.16 | US-10/1 | Given a trade that fails mid-transaction (e.g. a DB write error after the cash update), when it completes, then the whole trade is rolled back — no cash, position, trade, or snapshot row reflects it | FR-3.9 |
| AC-3.17 | US-10/2 | Given any point during a trade's execution, when the portfolio state is observed (read), then no partially-applied trade is visible — readers see only pre-trade or fully-committed post-trade state | FR-3.9 |
| AC-3.18 | US-10/3 | Given the Sprint 3 deliverable, when inspected, then atomicity coverage is at the DB-transaction level only — no container-restart durability E2E test ships this sprint (that check is Sprint 10, US-33) | FR-3.9, NFR-3.5 |
| AC-3.19 | US-8/6 | Given a trade that fails validation (e.g. over-sell, insufficient cash, unknown ticker), when `execute_trade` is called directly, then it raises `TradeRejectedError` whose `.message` equals the string `validate_trade` returns for the same inputs, and the transaction is rolled back | FR-3.16 |
| AC-3.20 | US-8/6 | Given an unexpected failure (e.g. a DB write error) during `execute_trade`, when it is called, then the exception propagates unwrapped and is NOT a `TradeRejectedError`, and the transaction is rolled back | FR-3.16 |
| AC-3.21 | US-8/6 | Given a validation failure, when `POST /api/portfolio/trade` is called, then the route returns the same 400 `{"error": ...}` body as before, and `TradeRejectedError` is importable via `from trading.validation import TradeRejectedError` for Sprint 7 | FR-3.17 |

## 5. Edge cases

| ID | Category | Condition | Expected behaviour | Source |
|---|---|---|---|---|
| EC-3.1 | Boundary | Sell quantity == held quantity | Succeeds; position row deleted, not zeroed | PRD EC-1; FR-3.10 |
| EC-3.2 | Boundary | Sell quantity == held qty + 1 | 400 over-sell `{"error": ...}`; no state change | PRD EC-3; FR-3.4 |
| EC-3.3 | Boundary | Buy with exactly enough cash (cost == cash_balance) | Succeeds; `cash_balance == 0.0` exactly | PRD EC-2; FR-3.11 |
| EC-3.4 | Boundary | Buy after a prior full sell (position was deleted) | Fresh INSERT; `avg_cost` = new fill price only | PRD EC-5; FR-3.10 |
| EC-3.5 | Input boundary | Fractional quantity (e.g. 0.5 shares) | Accepted; cash/position/trade math uses REAL, no rounding | PRD EC-4; FR-3.12 |
| EC-3.6 | Input boundary | `quantity` is 0 or negative | 400 `{"error": "Quantity must be greater than 0"}`; no trade | A6; FR-3.15 |
| EC-3.7 | Input boundary | `side` is not `"buy"` or `"sell"` | 400 `{"error": "Side must be 'buy' or 'sell'"}`; no trade | A6; FR-3.15 |
| EC-3.8 | Input boundary | Ticker has no cached quote (never tracked, or a case-variant string — the cache is case-sensitive per US-36) | 400 `{"error": "Unknown ticker: <ticker>"}`; no state change | PRD FR-14; FR-3.13; US-36 contract |
| EC-3.9 | Error state | Buy cost exceeds remaining cash | 400 insufficient-cash `{"error": ...}`; cash and positions untouched | PRD FR-14; FR-3.5 |
| EC-3.10 | Concurrency | Two trade requests for the same ticker execute simultaneously (double submit / two tabs) | Each is its own atomic transaction; final state is the serialized sum of both — no lost update, negative cash, or partial row | FR-3.9; US-10/2 |
| EC-3.11 | Concurrency | The 30s snapshot task fires while a trade is mid-transaction | The loop's read observes only committed state (pre- or post-trade), never a partial position/cash | FR-3.9; US-10/2 |
| EC-3.12 | Error state | A DB write fails mid-trade (e.g. constraint violation, IO error) after earlier writes applied | Whole transaction rolls back; route returns 500 `{"error": ...}`; zero partial changes | FR-3.9; Principle IV |
| EC-3.13 | State consistency | A position's ticker has no cached quote when `GET /api/portfolio` computes totals | Not reachable in Sprint 3 (every position entered via a buy that required a cached price; no watchlist-removal path exists until Sprint 4); if it nonetheless occurs, the endpoint MUST NOT crash — that position contributes 0 to total_value and its current_price/unrealized_pnl are omitted | D6; FR-3.1b; PRD EC-11 (Sprint 4 owns the durable path) |
| EC-3.14 | Input boundary | Sell for a ticker with no position row | Held = 0 → 400 over-sell `{"error": ...}` | FR-3.4; US-8/1 |
| EC-3.15 | Boundary | `GET /api/portfolio/history` with zero snapshots recorded | 200 with `[]` | FR-3.8; A4 |
| EC-3.16 | Boundary | `GET /api/portfolio` with no positions (fresh seed) | `positions: []`; `total_value == cash_balance` (10000.0) | FR-3.1b; US-6/4 |
| EC-3.17 | Input boundary | `quantity` is missing (field absent) or non-numeric (not coercible to a number; a JSON string such as `"10"` counts as non-numeric and is rejected, JSON numbers only, audit F1) | 400 `{"error": "Quantity must be greater than 0"}` (pinned A6, imported from `trading.validation` and compared programmatically — NOT a framework 422); no state change | A6; FR-3.15; S3-F10 (user decision 2026-10-09) |
| EC-3.18 | Error state | A caller must distinguish a rejected trade from an unexpected failure: `execute_trade` fails either on a `validate_trade` rejection or on a DB/IO error mid-trade | Validation failure raises `TradeRejectedError` (`.message` = the `validate_trade` string); a DB/IO error raises its own exception type, never `TradeRejectedError`, and the route returns 500 not 400; both cases roll back with zero partial state | FR-3.16; FR-3.17; D9 (user decision 2026-10-10) |

## 6. Test cases

| ID | Type | File | Input / steps | Expected | Covers |
|---|---|---|---|---|---|
| TC-3.1 | unit | `backend/tests/test_trading_validation.py` | `validate_trade(TradeIntent("ZZZZ", "buy", 1.0), positions={}, cash_balance=10000.0, fill_price=None)` | Returns `"Unknown ticker: ZZZZ"` (A3) | FR-3.13, FR-3.5, EC-3.8 |
| TC-3.2 | unit | `backend/tests/test_trading_validation.py` | `validate_trade(TradeIntent("AAPL", "sell", 15.0), positions={"AAPL": 10.0}, cash_balance=10000.0, fill_price=190.0)` | Returns `"Insufficient shares: cannot sell 15.0 of AAPL, only 10.0 held"` (A3) | FR-3.4, EC-3.2 |
| TC-3.3 | unit | `backend/tests/test_trading_validation.py` | `validate_trade(TradeIntent("TSLA", "buy", 50.0), positions={}, cash_balance=3200.0, fill_price=250.0)` | Returns `"Insufficient cash: requires $12,500.00, have $3,200.00"` — byte-identical to idea.md §9's exemplar error | FR-3.5, FR-3.6, EC-3.9, A3 |
| TC-3.4 | unit | `backend/tests/test_trading_validation.py` | `validate_trade(TradeIntent("V", "buy", 50.0), positions={}, cash_balance=10000.0, fill_price=200.0)` | Returns `None` (valid — cost 10000.0 equals cash exactly, EC-3.3) | FR-3.11, EC-3.3 |
| TC-3.5 | unit | `backend/tests/test_trading_validation.py` | `validate_trade(TradeIntent("AAPL", "buy", 0.0), ...)` and `TradeIntent("AAPL", "buy", -5.0), ...` | Returns `"Quantity must be greater than 0"` in both cases | FR-3.15, EC-3.6, A6 |
| TC-3.6 | unit | `backend/tests/test_trading_validation.py` | `validate_trade(TradeIntent("AAPL", "hold", 1.0), ...)` | Returns `"Side must be 'buy' or 'sell'"` | FR-3.15, EC-3.7, A6 |
| TC-3.7 | unit | `backend/tests/test_trading_validation.py` | `validate_trade(TradeIntent("PYPL", "sell", 5.0), positions={}, cash_balance=10000.0, fill_price=80.0)` | Returns `"Insufficient shares: cannot sell 5.0 of PYPL, only 0.0 held"` (no position ⇒ held 0) | FR-3.4, EC-3.14 |
| TC-3.8 | structural | `backend/tests/test_shared_validation.py` | Grep `backend/` EXCLUDING `backend/tests/**` (which `backend/market_data/**` and `backend/stream/**` — Sprint 1/2 dirs — are part of) for the five A3 error strings, and inspect that only `backend/trading/service.py` calls `validate_trade`, while `backend/portfolio/routes.py` calls `execute_trade` and imports `TradeRejectedError` (TC-3.35) | Each error string appears only inside `backend/trading/validation.py` in non-test source; no duplicated literal or parallel rule implementation anywhere outside `backend/tests/**` (Constitution Principle II). Tests themselves MUST NOT re-type the literals: route/integration tests import the A3/A6 constants from `trading.validation` and compare programmatically (convention pinned by S3-F4); `backend/portfolio/routes.py` contains no call to `validate_trade` | FR-3.7, FR-3.17, AC-3.11 |
| TC-3.9 | unit | `backend/tests/test_trade_execution.py` | Fresh seed (cash 10000.0), cached AAPL price 190.0; `POST /api/portfolio/trade` buy 10 AAPL | 200 `{ticker:"AAPL", side:"buy", quantity:10.0, price:190.0, executed_at:<ISO>}`; cash 8100.0 (no fee); positions row AAPL qty 10.0 avg_cost 190.0; 1 trades row (buy, 10.0, 190.0); 1 snapshot row `total_value` 10000.0 (= 8100.0 + 10×190.0), all in one commit (FR-3.9) | FR-3.1, FR-3.2, FR-3.14, FR-3.9, AC-3.1, AC-3.6 |
| TC-3.10 | unit | `backend/tests/test_average_cost.py` | Buy 10 AAPL at 190.0, then buy 10 more at 210.0 (cached price changed between) | `avg_cost == (190.0×10 + 210.0×10)/20 == 200.0`; quantity 20.0 | FR-3.2, AC-3.5 |
| TC-3.11 | unit | `backend/tests/test_average_cost.py` | Buy 4 @100.0, buy 4 @200.0 (avg 150.0), sell 3 @180.0, then buy 1 @200.0 | avg_cost 150.0 after buys; still 150.0 after the sell (unchanged, FR-3.3); `(150.0×5 + 200.0×1)/6 == 158.333...` after the final buy (assert approx / exact via Decimal math per D7) | FR-3.2, FR-3.3, AC-3.7 |
| TC-3.12 | unit | `backend/tests/test_trade_execution.py` | Buy 10 AAPL @190.0, then `POST` sell exactly 10 @190.0, then buy 5 @200.0 | Sell succeeds; `SELECT COUNT(*) FROM positions WHERE ticker='AAPL' AND user_id='default'` == 0 (deleted, not zeroed); cash back to 10000.0; the later buy creates a fresh row with `avg_cost` 200.0 | FR-3.10, AC-3.9, EC-3.1, EC-3.4 |
| TC-3.13 | unit | `backend/tests/test_portfolio_api.py` | Fresh seed, no trades; `GET /api/portfolio` | 200 `{cash_balance: 10000.0, total_value: 10000.0, positions: []}` | FR-3.1b, AC-3.4, EC-3.16 |
| TC-3.14 | unit | `backend/tests/test_portfolio_api.py` | Buy 10 AAPL @ cached 190.0 (cash 8100.0), then `GET /api/portfolio` | 200 `{cash_balance: 8100.0, total_value: 8100.0 + 10×<cached>, positions: [{ticker:"AAPL", quantity:10.0, avg_cost:190.0, current_price:<cached>, unrealized_pnl:(<cached>−190.0)×10.0}]}`, positions sorted alphabetically | FR-3.1, FR-3.1b, AC-3.4 |
| TC-3.15 | unit | `backend/tests/test_portfolio_api.py` | `POST /api/portfolio/trade` for a ticker never tracked (provider/cache returns None) | 400 `{"error": "Unknown ticker: ZZZZ"}`; cash, positions, trades, snapshots all unchanged | FR-3.13, FR-3.5, AC-3.10, EC-3.8 |
| TC-3.16 | unit | `backend/tests/test_trade_execution.py` | Cash 10000.0; `POST` buy 50 TSLA @ cached 250.0 (cost 12500.0) | 400 `{"error": "Insufficient cash: requires $12,500.00, have $10,000.00"}`; cash still 10000.0, 0 trades rows, 0 snapshot rows | FR-3.5, FR-3.6, AC-3.10, EC-3.9 |
| TC-3.17 | unit | `backend/tests/test_trade_execution.py` | Buy 10 AAPL @190.0, then `POST` sell 15 AAPL | 400 `{"error": "Insufficient shares: cannot sell 15.0 of AAPL, only 10.0 held"}`; position/cash/trades unchanged | FR-3.4, FR-3.6, AC-3.8, EC-3.2 |
| TC-3.18 | unit | `backend/tests/test_trade_execution.py` | `POST` buy 0.5 AAPL @ cached 190.0 | Success; position quantity 0.5; cash 10000.0 − 95.0 == 9905.0; 1 trades row quantity 0.5 (fractional accepted, no rounding) | FR-3.12, AC-3.3, EC-3.5 |
| TC-3.19 | unit | `backend/tests/test_trade_execution.py` | Cash 10000.0; `POST` buy 50 V @ cached 200.0 (cost exactly 10000.0) | Success; `cash_balance == 0.0` exactly | FR-3.11, AC-3.2, EC-3.3 |
| TC-3.20 | unit | `backend/tests/test_trade_atomicity.py` | Monkeypatch the `trades` INSERT to raise after the cash UPDATE has executed; run a buy | Whole trade rolls back: cash unchanged, no position row, no snapshot row; exception surfaces as 500 `{"error": ...}`; zero partial state (Principle IV) | FR-3.9, AC-3.12, AC-3.16, AC-3.17, EC-3.12 |
| TC-3.21 | integration | `backend/tests/test_trade_atomicity.py` | Two threads each `POST` buy 5 AAPL @190.0 against cash 10000.0 simultaneously (real sqlite connections, same app state) | Both trades applied serially (or the state is the serialized sum): cash 8100.0, position qty 10.0, 2 trades rows, 2 snapshot rows — never negative cash or a lost update | FR-3.9, EC-3.10 |
| TC-3.22 | integration | `backend/tests/test_trade_atomicity.py` | Thread A opens `BEGIN IMMEDIATE`, updates cash, sleeps before COMMIT; thread B calls `GET /api/portfolio` concurrently | B observes only committed state (pre- or post-trade), never a half-applied cash/position | FR-3.9, AC-3.17, EC-3.11 |
| TC-3.23 | unit | `backend/tests/test_portfolio_snapshots.py` | After one successful buy (TC-3.9 setup), query `portfolio_snapshots` | Exactly one post-trade row with `total_value == cash + Σ(qty × current_price)` — identical to `GET /api/portfolio`'s total — and an ISO `recorded_at` | FR-3.8, FR-3.9, AC-3.14 |
| TC-3.24 | unit | `backend/tests/test_portfolio_snapshots.py` | Run `run_snapshot_loop(interval_seconds=0.1)` with static prices; wait ~0.55s; cancel via the task handle — the cancel path is loop teardown at process shutdown, or the test calling `.cancel()` on the asyncio task handle directly | 4-6 rows appended, each `total_value` consistent with the portfolio state at that moment; the task stops cleanly on shutdown | FR-3.8, AC-3.14, EC-3.11 |
| TC-3.25 | unit | `backend/tests/test_portfolio_snapshots.py` | Seed a few snapshots (incl. one post-trade), then `GET /api/portfolio/history`; repeat on an empty table | 200 `[{total_value, recorded_at}, ...]` ordered ascending by `recorded_at`; `[]` when none exist | FR-3.8, AC-3.13, EC-3.15 |
| TC-3.26 | unit | `backend/tests/test_portfolio_snapshots.py` | Run the 0.1s snapshot loop for 10 cycles; `SELECT COUNT(*) FROM portfolio_snapshots` | 10 rows — no pruning, expiry, or deletion    | FR-3.8, NFR-3.4, AC-3.15 |
| TC-3.27 | unit | `backend/tests/test_portfolio_api.py` | Manually insert a `positions` row for an untracked ticker with no cache quote (Sprint 2 TC-2.15-style direct SQL), then `GET /api/portfolio` | 200, no crash; that position contributes 0 to total_value and is omitted from the price/P&L fields (D6) | FR-3.1b, EC-3.13 |
| TC-3.28 | structural | `backend/tests/test_trade_atomicity.py` (review) | Scan ONLY the test files authored by this sprint (the files named in this spec's section 6) for any subprocess/docker/process-restart durability test (grep for `restart`, `docker`, `scripts/start`); Sprint 1's pre-existing `backend/tests/test_docker_skeleton.py` (TC-1.18/1.22 — container up/down and no-reseed-on-restart checks) is explicitly out of scope | No test this sprint restarts the app process to verify trade durability — atomicity coverage is DB-transaction level only (the intent of AC-3.18); the restart proof is Sprint 10 US-33 | AC-3.18, NFR-3.5 |
| TC-3.29 | unit (route-level) | `backend/tests/test_portfolio_api.py` | Fresh seed (cash 10000.0); `POST /api/portfolio/trade` `{ticker:"AAPL", quantity:1.0, side:"hold"}` (invalid `side`) | Route returns **400** `{"error": "Side must be 'buy' or 'sell'"}` — the pinned A6 message imported from `trading.validation` and compared programmatically (S3-F4). Critically: NOT a 422 schema rejection (no `Literal['buy','sell']` constraint, D8/S3-F1). Cash 10000.0, 0 positions, 0 trades, 0 snapshots — all unchanged | FR-3.15, FR-3.5, FR-3.6, EC-3.7, AC-3.10, D8 |
| TC-3.30 | unit (route-level) | `backend/tests/test_portfolio_api.py` | Fresh seed (cash 10000.0); `POST /api/portfolio/trade` `{ticker:"AAPL", quantity:0, side:"buy"}` (invalid `quantity`) | Route returns **400** `{"error": "Quantity must be greater than 0"}` — the pinned A6 message imported from `trading.validation` and compared programmatically (S3-F4). Critically: NOT a 422 schema rejection (no `Field(gt=0)` constraint, D8/S3-F1). Cash 10000.0, 0 positions, 0 trades, 0 snapshots — all unchanged | FR-3.15, FR-3.5, FR-3.6, EC-3.6, AC-3.10, D8 |
| TC-3.31 | unit (route-level) | `backend/tests/test_portfolio_api.py` | Fresh seed (cash 10000.0); `POST /api/portfolio/trade` `{ticker:"AAPL", side:"buy"}` (MISSING `quantity`) and `{ticker:"AAPL", quantity:"abc", side:"buy"}` (NON-NUMERIC `quantity`) | Route returns **400** `{"error": "Quantity must be greater than 0"}` for both — the pinned A6 message imported from `trading.validation` and compared programmatically (S3-F4). Explicitly NOT a 422 schema rejection (unconstrained parse maps missing/non-numeric to a non-positive quantity, D8/S3-F10). Cash 10000.0, 0 positions, 0 trades, 0 snapshots — all unchanged | FR-3.15, FR-3.5, FR-3.6, EC-3.17, AC-3.10, D8 |
| TC-3.32 | unit | `backend/tests/test_trade_execution.py` | Call `execute_trade` directly (real sqlite connection) for each rejection: over-sell, insufficient cash, unknown ticker, `side="hold"`, `quantity=0`; catch with `pytest.raises(TradeRejectedError)` imported from `trading.validation` | Each raises `TradeRejectedError`; `exc.message` equals the matching constant/formatted string imported from `trading.validation` (compared programmatically, S3-F4) and equals what `validate_trade` returns for the same inputs; cash, positions, trades, snapshots unchanged; after each `pytest.raises(TradeRejectedError)`, `connection.in_transaction is False` and a second connection, opened with `timeout=0`, can run `BEGIN IMMEDIATE` immediately with no `sqlite3.OperationalError` raised (no leaked write lock) | FR-3.16, AC-3.19, EC-3.18 |
| TC-3.33 | unit | `backend/tests/test_trade_atomicity.py` | Monkeypatch the `trades` INSERT to raise `sqlite3.OperationalError` after the cash UPDATE (TC-3.20 setup); call `execute_trade` directly | Raises `sqlite3.OperationalError` (propagated unwrapped); `not isinstance(exc, TradeRejectedError)`; rollback leaves zero partial state; `connection.in_transaction is False` and a second probe connection, opened with `timeout=0`, can run `BEGIN IMMEDIATE` immediately with no `sqlite3.OperationalError` raised (no leaked write lock) | FR-3.16, AC-3.20, EC-3.18, EC-3.12 |
| TC-3.34 | unit (route-level) | `backend/tests/test_portfolio_api.py` | `POST /api/portfolio/trade` for an over-sell and for an unknown ticker; and, with `execute_trade` monkeypatched to raise `TradeRejectedError("x")` | 400 `{"error": <constant imported from trading.validation>}` identical to the pre-change body (key `error` only); the monkeypatched case returns 400 `{"error": "x"}` (route uses `exc.message`); the TC-3.33 DB-failure case via the route returns 500 `{"error": ...}` | FR-3.17, AC-3.20, AC-3.21, EC-3.18 |
| TC-3.35 | structural | `backend/tests/test_shared_validation.py` | Inspect `backend/`: `class TradeRejectedError` is defined exactly once, in `backend/trading/validation.py`; `backend/trading/service.py` and `backend/portfolio/routes.py` import it from there | Exactly one definition, in `backend/trading/validation.py`; importable via `from trading.validation import TradeRejectedError` | FR-3.17, AC-3.21 |

## 7. Constitution and non-functional checks

| Principle / NFR | How this sprint meets it | Verified by |
|---|---|---|
| I. Fixed v1 Scope, No Silent Expansion | Only US-6..US-10's portfolio/trading scope ships inside `backend/portfolio/**` + `backend/trading/**`; no watchlist/chat/UI/streaming/auth or analytics code is added | review check against §8 |
| II. One Shared Validation Path | US-8 builds the single `validate_trade` function/module (Constitution Principle II in effect); the manual endpoint's route reaches it via `execute_trade` this sprint, Sprint 7's AI action executor calls the same function — no per-caller duplicate rules | TC-3.8, AC-3.11 |
| III. Simulated Money, Honest Framing | Not applicable this sprint — no UI exists yet; the disclaimer ships in Sprint 6 (US-16b) | review check (deferred) |
| IV. Data Integrity Over Features | Each trade is one atomic DB transaction (cash, position, trades append, snapshot); any failure rolls the whole trade back — no partial state observable (EC-3.10..3.12) | TC-3.20, TC-3.21, TC-3.22 |
| V. Single-User Simplicity by Design | All rows written keyed 'default' (`users_profile.id='default'`; `positions`/`trades`/`portfolio_snapshots` `user_id='default'`); no auth/session/multi-tenant scaffolding added | review check |
| VI. Test-Gated Delivery | pytest coverage for the validation path (every rule + exact message, incl. missing/non-numeric quantity), trade execution (avg-cost, full-sell delete, fractional, exact-cash), atomicity (rollback + concurrency), and snapshots (cadence, post-trade, history, no-pruning) | TC-3.1..TC-3.35 |
| VII. Process Fit for a Solo Build | No velocity/analytics/instrumentation tracking introduced | review check |
| NFR-4 (trade atomicity) | Single-transaction execution with rollback on any failure; the cross-restart durability proof itself is Sprint 10 US-33 (NFR-3.5) | TC-3.20, TC-3.21 |
| NFR-5 (durability) | Foundation only this sprint — writes go to the bind-mounted SQLite file; full cross-restart proof is Sprint 10 US-33 | review check (deferred) |
| NFR-6 (append-only snapshots) | Snapshot loop appends only; no DELETE/expiry code path exists | TC-3.26 |

## 8. Out of scope

- Watchlist add/remove endpoints and mode-dependent ticker validation (Sprint 4)
- Massive market-data client (Sprint 4)
- Extending the SSE stream to position-held tickers, or keeping them tracked after a watchlist removal (PRD FR-11 / EC-11 — Sprint 4 owns `backend/watchlist/**` and the untrack decision; this sprint does not touch `backend/stream/**`)
- Frontend consumption of `/api/portfolio*` — header, positions table, trade bar, heatmap, P&L chart (Sprints 5-6)
- AI chat backend and its reuse of `validate_trade` (Sprint 7 — this sprint builds the reusable function only)
- `LLM_MOCK` and chat execution (Sprint 7)
- Full multi-stage Docker packaging and start/stop scripts (Sprint 9)
- Container-restart durability E2E proof (Sprint 10, US-33)
- Limit orders, short selling as a product feature, auth/multi-tenancy, analytics/instrumentation (v2 / PRD §9; ADR-006; Constitution Principles I, V)
- **Sprint 6 note (S3-F6):** the trade path passes the ticker case through exactly as typed (EC-3.8: cache is case-sensitive → `Unknown ticker: aapl` for a lowercase input), while Sprint 4's watchlist path normalizes tickers to uppercase; the spec is internally consistent, but Sprint 6 MUST NOT silently inherit this convention — it must make an explicit decision on which convention the trade bar/UI enforces before wiring the frontend.
- Any edit to `app/main.py` beyond the single `app.include_router(portfolio_router)` line — Sprint 3 writes EXACTLY that one include line and nothing else there; `backend/portfolio/routes.py` defines the router (S3-F7) — or any edit to `backend/stream/**`; the snapshot task starts lazily with a once-guard from the first `/api/portfolio*` request inside `backend/portfolio/**` and is cancelled on shutdown via its task handle — there is no router-level startup event handler (D4)

## 9. Open items

- **A3** CONFIRMED (2026-10-09, user-approved) The five validation error messages are pinned as literal constants in `backend/trading/validation.py`: `"Side must be 'buy' or 'sell'"`, `"Quantity must be greater than 0"`, `"Unknown ticker: <ticker>"`, `"Insufficient cash: requires $<cost>, have $<cash_balance>"` (money as `$#,###.##` — the format of idea.md §9's exemplar `"requires $12,500.00, have $3,200.00"`), and `"Insufficient shares: cannot sell <qty> of <ticker>, only <held> held"` (quantities as `str(float)`).
- **A4** CONFIRMED (2026-10-09, user-approved) `GET /api/portfolio` and `GET /api/portfolio/history` return exactly the shapes in §3.2/§3.3 (snake_case field names mirroring the US-35 schema columns; positions sorted alphabetically by ticker; history ordered ascending by `recorded_at`).
- **A5** CONFIRMED (2026-10-09, user-approved) A successful `POST /api/portfolio/trade` returns 200 with the executed-trade record `{ticker, side, quantity, price, executed_at}`.
- **A6** CONFIRMED (2026-10-09, user-approved) A trade request with `side` outside `buy`/`sell` or `quantity` ≤ 0 is rejected with 400 (pinned messages in A3).
- **D1** DECISION Module layout: `backend/trading/validation.py` (pure rules + A3/A6 constants), `backend/trading/service.py` (atomic execution), `backend/portfolio/routes.py` (the three endpoints + the lazily-started, once-guarded snapshot task), `backend/portfolio/snapshots.py` (background loop + shared valuation) — mirrors Sprint 1's D1 precedent; file names may be adjusted but the validation rules and the execution service must stay importable from `backend/trading/**` so Sprint 7 imports the same names. No router-level startup/shutdown event handler exists (S3-F3); task lifecycle is lazy-start + task-handle cancel.
- **D2** DECISION `validate_trade` is a pure function taking (intent, positions map, cash, fill_price) — no DB/cache access — so Sprint 7 can call it byte-identically without touching the engine, and unit tests need no database.
- **D3** DECISION Each trade uses one connection with `BEGIN IMMEDIATE` before the read (write lock acquired before read → concurrent read-modify-write trades serialize instead of lost-updating or deadlocking), explicit COMMIT at the end, ROLLBACK on any exception, with a busy timeout on the connection; inherits Sprint 1 D3 (synchronous stdlib `sqlite3`).
- **D4** DECISION The 30s snapshot loop is started LAZILY with a once-guard (a module/instance-level flag + the `asyncio` task handle) from the first `/api/portfolio*` request inside `backend/portfolio/routes.py` — not via any startup event handler, because FastAPI/Starlette provide no router-level startup/shutdown event. Router registration is the ONLY touch to `app/main.py`: a single `app.include_router(portfolio_router)` line (user-approved 2026-10-09, the only exception to Sprint 2's main.py ownership — S3-F7); Sprint 3 writes exactly that line and nothing else there. The running task is cancelled on shutdown through its task handle (loop teardown at process shutdown, or explicit `.cancel()` on the handle). The loop takes `interval_seconds` (default 30.0) so tests run it at a short interval; guard + handle live inside `backend/portfolio/**`.
- **D5** DECISION One shared valuation function `compute_total_value(cash, positions, get_price)` used by both `GET /api/portfolio` and the snapshot writer — because the header total (Sprint 5) and the P&L chart (Sprint 6) must never drift apart, and the PRD gives no separate snapshot-valuation rule.
- **D6** DECISION If a position's ticker has no cached quote during valuation (unreachable in Sprint 3 — every position entered via a buy that required a cached price, and no watchlist-removal path exists yet), that position contributes 0 to the total and its current_price/unrealized_pnl fields are omitted rather than the endpoint crashing; this is a defensive no-crash guard ONLY, and Sprint 4 owns the durable unquoted-position policy (valuation vs. omission) for Sprint 6's consumption (S3-F5).
- **D7** DECISION No epsilon in the cash-eligibility comparison (`cost > cash_balance` rejects, `cost == cash_balance` passes literally) — matching PRD EC-2's "exactly enough cash succeeds" wording; test fixtures use exactly-representable values (e.g. 50.0 × 200.0) so "`cash_balance == 0.0`" is literal, not approximate.
- **D8** DECISION The trade request model is deliberately UNCONSTRAINED at the parse layer: `ticker`/`side` are raw `str`, `quantity` is a plain `float` (integers coerced only, FR-3.12) — with NO Pydantic `Literal['buy','sell']` or `Field(gt=0)` constraints. Reason: a strict schema model would make FastAPI reject with 422 `{"detail": ...}` and bypass the pinned A6/A3 400 messages, which MUST be the only rejection shape for any invalid side/quantity (FR-3.5, FR-3.15, A6, S3-F1). The same applies to a MISSING or NON-NUMERIC `quantity` (S3-F10, user decision 2026-10-09): it MUST NOT surface as a 422 — the unconstrained parse maps it to a non-positive quantity before `validate_trade` is called, so the single `quantity <= 0` rule emits the pinned A6 message, with no new pinned string. All semantic validation therefore lives exclusively in `validate_trade` (§3.4), verified at route level by TC-3.29/TC-3.30/TC-3.31.
- **D9** DECISION (user decision, 2026-10-10, recorded in `planning/sprint.md` Sprint 3, US-8 last acceptance criterion) `execute_trade` reports a validation failure through a dedicated typed exception, `TradeRejectedError` (defined once in `backend/trading/validation.py`, `.message: str` = the exact `validate_trade` string), so a caller can tell a rejected trade from an unexpected error: the route (now) maps it to 400 `{"error": exc.message}`, Sprint 7's chat executor (later) imports the same class via `from trading.validation import TradeRejectedError`. Any other exception rolls back and propagates unwrapped (route: 500). The route's HTTP output is unchanged. Why in `validation.py`: next to the constants and `validate_trade`, so Sprint 7 has one import site and Principle II's single path stays in one module. Rejected: returning an error string/tuple from `execute_trade` (callers could not distinguish it from success shapes without sentinel checks) and catching bare `Exception` (conflates rejection with failures).

- **D10** DECISION (user-approved, 2026-10-14, PR #17 review blocker B1) The pinned import path is `from trading.validation import TradeRejectedError` (NOT `backend.trading.validation`). Reason: the repo imports from the `backend/` root (as `db`, `market_data`); a `backend.` alias would load a second module object and create two distinct `TradeRejectedError` classes, so `except` clauses would silently miss. FR-3.17, AC-3.21, TC-3.32, TC-3.35 and Sprint 7 / Sprint 10 text amended to match.
- **D11** DECISION (2026-10-14, PR #17 review) Numeric-string quantity (`"10"`) is rejected with 400 `Quantity must be greater than 0` (JSON numbers only; audit F1). Tests: TC-3.31.
- **D12** DECISION (2026-10-14, PR #17 review) Full-sell detection is tolerant of float dust in both directions: a sell with `|held - sold| <= 1e-9` is a full sell (position deleted); `validate_trade` rejects only `quantity > held + 1e-9`. Real oversells (e.g. +1e-6) are still rejected. Example: 0.7 + 0.1 = 0.7999999999999999, sell 0.8 succeeds. Tests: `test_float_dust_*`, `test_dust_tolerance_does_not_allow_real_oversell`.
- **D13** DECISION (2026-10-14) The "Unknown ticker: <t>" error echoes at most 32 characters of the ticker (then `...`); text otherwise unchanged. The snapshot loop logs failed ticks (logger `portfolio.snapshots`) and keeps running. TC-3.24 bound restored to 4-6; TC-3.22-style mid-trade loop test added. Accepted deviations: `app/main.py` needs one include line plus its import; `tests/test_health.py` TC-1.3 edit and `tests/conftest.py` are in the spirit of Principle VI.

## 10. Coverage

`python3 .claude/agents/technical-product-manager/skills/tracing-spec-coverage/scripts/check_spec.py planning/specs/sprint-3.md --plan planning/sprint.md --sprint 3` → `OK` (re-run 2026-10-10 after round-4 findings S3-F1..S3-F4; no findings remain)
