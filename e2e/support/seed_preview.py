from __future__ import annotations

import json
import os
import secrets
import sqlite3
import hashlib
from pathlib import Path
from datetime import UTC, datetime


E2E_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = E2E_ROOT.parent
DB_PATH = E2E_ROOT / ".tmp" / "playwright.sqlite3"
SEED_PATH = E2E_ROOT / "fixtures" / "feat-001-private-to-do-list-with-login.seed.json"
MIGRATION_PATH = PROJECT_ROOT / "backend" / "migrations" / "001_tasks_and_purge_audit.sql"
PASSWORD = "playwright-password"
PBKDF2_ITERATIONS = 390_000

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


def main() -> int:
    E2E_ROOT.joinpath(".tmp").mkdir(parents=True, exist_ok=True)
    seed = json.loads(SEED_PATH.read_text(encoding="utf-8"))
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.executescript(MIGRATION_PATH.read_text(encoding="utf-8"))
        conn.executescript(PREVIEW_SCHEMA)
        reset_database(conn, seed)
    return 0


def reset_database(conn: sqlite3.Connection, seed: dict) -> None:
    now = utc_now()
    accounts = {account["id"]: account for account in seed["accounts"]}
    tasks = {task["id"]: task for task in seed["tasks"]}
    ownership = {
        item["taskId"]: item["accountId"]
        for item in seed["taskOwnership"]
    }
    scenario_task_ids = []
    for scenario in seed["scenarios"].values():
        scenario_task_ids.extend(scenario.get("tasks", []))

    cursor = conn.cursor()
    cursor.execute("DELETE FROM preview_session")
    cursor.execute("DELETE FROM seed_task_bookkeeping")
    cursor.execute("DELETE FROM task")
    cursor.execute("DELETE FROM preview_account")

    for account in accounts.values():
        if not account.get("active"):
            continue
        cursor.execute(
            """
            INSERT INTO preview_account (
                id, email, password_hash, role, initial_login,
                created_at, updated_at
            )
            VALUES (?, ?, ?, ?, 1, ?, ?)
            """,
            (
                account["id"],
                account["email"].strip().lower(),
                hash_password(PASSWORD),
                account.get("role", "invited user"),
                now,
                now,
            ),
        )

    for task_id in dict.fromkeys(scenario_task_ids):
        task = tasks[task_id]
        owner_id = ownership[task_id]
        cursor.execute(
            """
            INSERT INTO task (id, owner_id, title, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (task["id"], owner_id, task["title"], task["status"], now, now),
        )

    conn.commit()


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        PBKDF2_ITERATIONS,
    ).hex()
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt}${digest}"


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


if __name__ == "__main__":
    raise SystemExit(main())
