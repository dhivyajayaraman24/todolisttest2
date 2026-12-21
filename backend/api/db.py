"""Shared database configuration, connections and migrations."""

from __future__ import annotations

import re
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from .config import Settings, get_settings

try:
    import psycopg
    from psycopg.rows import dict_row
except ImportError:  # pragma: no cover - exercised when postgres is unused.
    psycopg = None
    dict_row = None


BACKEND_ROOT = Path(__file__).resolve().parents[1]
MIGRATION_PATH = BACKEND_ROOT / "migrations" / "001_tasks_and_purge_audit.sql"
PREVIEW_SCHEMA = """
CREATE TABLE IF NOT EXISTS preview_account (
    id TEXT PRIMARY KEY,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL,
    initial_login INTEGER NOT NULL DEFAULT 1,
    disabled_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS preview_session (
    id TEXT PRIMARY KEY,
    account_id TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (account_id) REFERENCES preview_account (id)
);

CREATE INDEX IF NOT EXISTS idx_preview_session_account
    ON preview_session (account_id);

CREATE TABLE IF NOT EXISTS seed_task_bookkeeping (
    account_id TEXT NOT NULL,
    seed_key TEXT NOT NULL,
    task_id TEXT NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY (account_id, seed_key)
);
"""


class DatabaseConfigurationError(RuntimeError):
    """Raised when the runtime cannot safely choose a database."""


class DatabaseOperationError(RuntimeError):
    """Raised when a database operation fails with sanitized context."""


class Database:
    """Small SQL helper that supports PostgreSQL and local preview SQLite."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.url = self._resolve_url()
        self.is_postgres = self.url.startswith(("postgres://", "postgresql://"))

    def _resolve_url(self) -> str:
        if self.settings.database_url:
            return self.settings.database_url
        if not self.settings.local_preview:
            msg = "DATABASE_URL is required outside explicit local preview."
            raise DatabaseConfigurationError(msg)
        path = Path(self.settings.preview_sqlite_path)
        if not path.is_absolute():
            path = BACKEND_ROOT / path
        return f"sqlite:///{path}"

    @contextmanager
    def connect(self) -> Iterator[Any]:
        """Yield a connection to the configured shared application store."""
        if self.is_postgres:
            if psycopg is None:
                msg = "Install psycopg to use PostgreSQL DATABASE_URL."
                raise DatabaseConfigurationError(msg)
            try:
                with psycopg.connect(self.url, row_factory=dict_row) as conn:
                    yield conn
            except Exception as exc:
                raise DatabaseOperationError("Database operation failed.") from exc
            return

        path = self.url.removeprefix("sqlite:///")
        db_path = Path(path)
        try:
            db_path.parent.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(db_path)
            try:
                conn.row_factory = sqlite3.Row
                conn.execute("PRAGMA foreign_keys = ON")
                yield conn
            finally:
                conn.close()
        except (OSError, sqlite3.Error) as exc:
            raise DatabaseOperationError("Database operation failed.") from exc

    def bind(self, sql: str) -> str:
        """Convert named placeholders to the active driver's style."""
        if not self.is_postgres:
            return sql
        return re.sub(r":([a-zA-Z_][a-zA-Z0-9_]*)", r"%(\1)s", sql)

    def migrate(self) -> None:
        """Apply idempotent schema used by tasks, seed and preview auth."""
        self._apply_statements(MIGRATION_PATH.read_text(encoding="utf-8"))

    def migrate_preview(self) -> None:
        """Apply local preview-only auth and seed bookkeeping schema."""
        if not self.settings.local_preview:
            msg = "Preview schema requires explicit local preview mode."
            raise DatabaseConfigurationError(msg)
        self._apply_statements(PREVIEW_SCHEMA)

    def _apply_statements(self, sql_script: str) -> None:
        """Apply a semicolon-delimited idempotent SQL script."""
        statements = [
            statement.strip()
            for statement in sql_script.split(";")
            if statement.strip()
        ]
        with self.connect() as conn:
            cursor = conn.cursor()
            try:
                for statement in statements:
                    cursor.execute(statement)
                conn.commit()
            except Exception as exc:
                conn.rollback()
                raise DatabaseOperationError("Database migration failed.") from exc


def get_database(settings: Settings | None = None) -> Database:
    """Return the configured shared database helper."""
    return Database(settings)
