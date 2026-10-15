"""POST /api/chat and GET /api/chat."""
from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse

from chat import store
from chat.service import handle_chat_turn
from db.connection import get_connection

chat_router = APIRouter()


def _history_sync() -> list[dict]:
    conn = get_connection()
    try:
        return store.list_messages(conn)
    finally:
        conn.close()


@chat_router.post("/api/chat")
async def post_chat(request: Request):
    try:
        body = await request.json()
    except Exception:
        body = None
    message = body.get("message") if isinstance(body, dict) else None
    result = await handle_chat_turn(message, request.app.state.market_data_provider)
    return JSONResponse(status_code=result.status, content=result.body)


@chat_router.get("/api/chat")
async def get_chat():
    return await run_in_threadpool(_history_sync)


__all__ = ["chat_router"]
