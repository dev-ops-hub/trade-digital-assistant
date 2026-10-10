# Trade Digital Assistant — Backend

FastAPI backend for the Trade Digital Assistant. Single process, single port (8000),
single-user, SQLite via a bind-mounted `db/` directory.

## Layout

- `app/` — FastAPI application (`main.py`) and API routers (`api/health.py`).
- `db/` — SQLite connection, schema (DDL), lazy-init, and seed data.
- `market_data/` — the market-data abstraction contract (Protocol, `PriceQuote`,
  `PriceCache`, and the mode-selection factory). Concrete simulator (Sprint 2)
  and Massive client (Sprint 4) implement this contract.

## Develop

```bash
uv sync                                  # installs from the committed uv.lock
uv run pytest                            # run the test suite
uv run uvicorn app.main:app --port 8000  # run the server
```

## Health check

```
GET /api/health  ->  200 {"status": "ok"}
```