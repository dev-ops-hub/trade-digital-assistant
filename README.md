# Trade Digital Assistant

An AI-powered trading workstation: live streaming prices, a simulated portfolio, and an LLM chat assistant that can analyze your positions and place trades for you. It runs as a single Docker container on one port, with no login.

> **All money and trades are simulated.** This is not financial advice and not a venue for real-money trading.

## Features

- Watchlist of 10 default tickers with live prices over SSE, flash animations and sparklines
- $10,000 of virtual cash, buy and sell at market from a trade bar, with portfolio chart, positions table and heatmap
- AI chat panel that explains your portfolio and executes trades and watchlist changes through the same validation as manual trades
- Built-in market simulator by default; real data via Massive if you add an API key
- Portfolio state kept in a local SQLite file under `db/`, durable across restarts

## Quick start

Requirements: Docker (daemon running).

1. Create a `.env` file in the repo root:

   ```bash
   # Needed for real AI chat replies (OpenRouter)
   OPENROUTER_API_KEY=your-openrouter-api-key-here

   # Optional: real market data from Massive. Leave empty to use the simulator.
   MASSIVE_API_KEY=

   # Optional: "true" gives deterministic mock AI replies (no API key, no cost)
   LLM_MOCK=false
   ```

2. Start the app:

   | Platform | Start | Stop |
   |---|---|---|
   | macOS / Linux | `scripts/start_mac.sh` | `scripts/stop_mac.sh` |
   | Windows (PowerShell) | `scripts/start_windows.ps1` | `scripts/stop_windows.ps1` |

   The first run builds the image, which takes a few minutes. Add `--build` to force a rebuild. Start and stop are safe to repeat.

3. Open <http://localhost:8000>.

Stopping removes the container but never touches `db/`, so your portfolio is still there on the next start. You can open `db/` with any SQLite tool, back it up, or delete it to start fresh.

The API is unauthenticated and port 8000 is published on all host interfaces (v1 is single-user and self-hosted). Do not expose it to an untrusted network. The Windows scripts have only been verified statically so far.

## Health check

```bash
curl http://localhost:8000/api/health
```

## Development

| Area | Location | Tests |
|---|---|---|
| Backend (FastAPI, SQLite) | `backend/` | `cd backend && uv run pytest` |
| Frontend (Next.js static export) | `frontend/` | `cd frontend && npm test` |
| Packaging and scripts | `Dockerfile`, `scripts/` | `cd backend && uv run pytest ../scripts/tests` (needs Docker; builds the real image) |

The production image is multi-stage: Node builds the static export, and a single Python process serves it together with all `/api/*` routes.

## Project docs

- [`agent-docs/idea.md`](agent-docs/idea.md): product specification
- [`planning/product-req-document(PRD).md`](planning/product-req-document(PRD).md): requirements
- [`planning/sprint.md`](planning/sprint.md): sprint plan and status
- [`planning/constitution.md`](planning/constitution.md): engineering principles
- [`planning/specs/`](planning/specs/): per-sprint specs
- [`planning/ux/`](planning/ux/): UI design
