"""Database package: connection, schema (DDL), lazy-init, and seed data.

Sprint 1 establishes the schema/seed home (`backend/db/`) that Sprint 3+ build
on. Public surface re-exported here so `app.main` can rely on a single stable
import (`from db import init_db`).
"""

from db.connection import DB_PATH, get_connection
from db.schema import create_tables, init_db

__all__ = ["DB_PATH", "get_connection", "create_tables", "init_db"]