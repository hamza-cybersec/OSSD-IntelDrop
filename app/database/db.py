"""
Database connection management for IntelDrop.

Owner: Hamiz Ahmed Khan (Database Architect & Backend Infrastructure Engineer)

This module owns the SQLite connection lifecycle. It exposes a single
`get_connection()` helper that returns a row-factory connection with foreign
keys enabled, and an `init_db()` routine that builds the schema from
``schema.sql`` on first run.

Connections are stored on Flask's application context (``g``) so a single
connection is reused per request and automatically closed at teardown.
"""
from __future__ import annotations

import os
import sqlite3
from pathlib import Path

from flask import current_app, g

SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def get_connection() -> sqlite3.Connection:
    """Return a per-request SQLite connection.

    The connection uses ``sqlite3.Row`` so query results behave like dicts,
    and enables foreign key enforcement (off by default in SQLite).
    """
    if "db" not in g:
        db_path = current_app.config["DATABASE_PATH"]
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        conn = sqlite3.connect(db_path, detect_types=sqlite3.PARSE_DECLTYPES)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        g.db = conn
    return g.db


def close_connection(exception: BaseException | None = None) -> None:
    """Close the request-scoped connection if one was opened."""
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def init_db(db_path: str | None = None) -> None:
    """Create all tables from ``schema.sql``.

    Safe to call repeatedly: the schema uses ``CREATE TABLE IF NOT EXISTS``.
    When ``db_path`` is given the function works outside an app context, which
    is handy for tests and the seed script.
    """
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")

    if db_path is None:
        conn = get_connection()
        conn.executescript(schema_sql)
        conn.commit()
        return

    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(schema_sql)
        conn.commit()
    finally:
        conn.close()


def register(app) -> None:
    """Wire connection teardown and an ``init-db`` CLI command into the app."""
    app.teardown_appcontext(close_connection)

    @app.cli.command("init-db")
    def init_db_command() -> None:  # pragma: no cover - exercised via CLI
        init_db()
        print(f"Initialised database at {app.config['DATABASE_PATH']}")
