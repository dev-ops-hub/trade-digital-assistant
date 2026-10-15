"""chat_messages persistence: the only table the chat code writes directly (NFR-7.7)."""
from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone

from chat.constants import USER_ID


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def persist_turn(conn: sqlite3.Connection, user_content: str, assistant_content: str, actions: dict) -> None:
    """Write the user row then the assistant row in one BEGIN IMMEDIATE transaction.

    On any failure the transaction is rolled back so no partial turn is stored.
    `created_at` is generated here, at commit time, never by the caller.
    """
    sql = "INSERT INTO chat_messages (id, user_id, role, content, actions, created_at) VALUES (?, ?, ?, ?, ?, ?)"
    conn.execute("BEGIN IMMEDIATE")
    try:
        conn.execute(sql, (str(uuid.uuid4()), USER_ID, "user", user_content, None, _now_iso()))
        conn.execute(
            sql, (str(uuid.uuid4()), USER_ID, "assistant", assistant_content, json.dumps(actions), _now_iso())
        )
        conn.commit()
    except BaseException:
        conn.rollback()
        raise


def recent_rows(conn: sqlite3.Connection, limit: int) -> list[sqlite3.Row]:
    """The `limit` most recent rows, returned oldest first."""
    rows = conn.execute(
        "SELECT role, content, actions FROM chat_messages WHERE user_id = ? "
        "ORDER BY created_at DESC, rowid DESC LIMIT ?",
        (USER_ID, limit),
    ).fetchall()
    return list(reversed(rows))


def list_messages(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute(
        "SELECT id, role, content, actions, created_at FROM chat_messages WHERE user_id = ? "
        "ORDER BY created_at ASC, rowid ASC",
        (USER_ID,),
    ).fetchall()
    return [
        {
            "id": r["id"],
            "role": r["role"],
            "content": r["content"],
            "actions": json.loads(r["actions"]) if r["actions"] is not None else None,
            "created_at": r["created_at"],
        }
        for r in rows
    ]
