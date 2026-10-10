"""FastAPI application.

Single process serving all `/api/*` routes on port 8000 (ADR-004). Sprint 1
registers only the health router; later sprints add routers one line at a time
(see the sprint plan's per-sprint `app/main.py` ownership notes).
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.health import router as health_router
from db import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Run lazy DB init once at startup (spec §3.3, decision D3)."""
    init_db()
    yield


app = FastAPI(title="Trade Digital Assistant", lifespan=lifespan)

app.include_router(health_router)