from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.health import router as health_router
from chat.routes import chat_router as chat_router
from db import init_db
from market_data.cache import PriceCache
from market_data.factory import get_market_data_provider
from portfolio.routes import router as portfolio_router
from stream.routes import router as stream_router
from watchlist.routes import router as watchlist_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    cache = PriceCache()
    provider = get_market_data_provider(cache)
    await provider.start()
    app.state.price_cache = cache
    app.state.market_data_provider = provider
    yield
    await provider.stop()


app = FastAPI(lifespan=lifespan)
app.include_router(health_router)
app.include_router(stream_router)
app.include_router(portfolio_router)
app.include_router(watchlist_router)
app.include_router(chat_router)
