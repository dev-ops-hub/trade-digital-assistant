"""One chat turn: validate, gather context, ask the model, act, persist, respond."""
from __future__ import annotations

import logging
import sqlite3
from dataclasses import dataclass

from chat import store
from chat.constants import (
    EMPTY_MESSAGE_ERROR,
    MALFORMED_OUTPUT_MESSAGE,
    PERSIST_ERROR_MESSAGE,
    PROVIDER_ERROR_MESSAGE,
)
from chat.context import load_history, load_portfolio_context
from chat.executor import execute_actions
from db.connection import get_connection
from llm.client import LLMProviderError, get_llm_response
from llm.prompt import build_messages
from llm.schema import LLMOutputError, parse_llm_output

logger = logging.getLogger(__name__)


@dataclass
class ChatResult:
    status: int
    body: dict


def _error(status: int, message: str) -> ChatResult:
    return ChatResult(status, {"error": message})


async def handle_chat_turn(message: object, provider) -> ChatResult:
    # 1. request-level validation
    if not isinstance(message, str) or not message.strip():
        return _error(400, EMPTY_MESSAGE_ERROR)

    conn = get_connection()
    try:
        # 2. context and history (the new message is not stored yet)
        context = load_portfolio_context(conn, provider)
        history = load_history(conn)

        # 3. the one LLM call
        try:
            raw = await get_llm_response(build_messages(context, history, message))
        except LLMProviderError:
            return _error(502, PROVIDER_ERROR_MESSAGE)

        # 4. parse; malformed output runs nothing
        trades_executed: list[dict] = []
        applied: list[dict] = []
        errors: list[dict] = []
        try:
            output = parse_llm_output(raw)
            reply = output.message
        except LLMOutputError as exc:
            logger.warning("LLM output rejected: %s", exc.reason)
            output = None
            reply = MALFORMED_OUTPUT_MESSAGE

        # 5. actions
        if output is not None:
            trades_executed, applied, errors = await execute_actions(output, provider=provider, connection=conn)

        # 6. persist before responding
        actions = {"trades_executed": trades_executed, "watchlist_changes_applied": applied, "errors": errors}
        try:
            store.persist_turn(conn, message, reply, actions)
        except sqlite3.Error:
            logger.exception("could not persist chat turn")
            errors = [*errors, {"type": "persistence", "error": PERSIST_ERROR_MESSAGE}]

        # 7. envelope
        return ChatResult(
            200,
            {"message": reply, "trades_executed": trades_executed, "watchlist_changes_applied": applied, "errors": errors},
        )
    finally:
        conn.close()
