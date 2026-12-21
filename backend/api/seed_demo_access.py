"""Seed local preview login access and initial task data."""

from __future__ import annotations

import sys
import uuid

from .config import Settings
from .db import Database, DatabaseConfigurationError, DatabaseOperationError
from .preview_auth import hash_password
from .task_repository import COMPLETED_STATUS, OPEN_STATUS, utc_now

SEED_ACCOUNT_ID = "seed-account-primary"
SEED_TASKS = [
    {
        "key": "review-supplier-invoice",
        "title": "Review the supplier invoice",
        "status": OPEN_STATUS,
    },
    {
        "key": "confirm-opening-hours",
        "title": "Confirm next week's opening hours",
        "status": OPEN_STATUS,
    },
    {
        "key": "send-stock-order",
        "title": "Send the stock order",
        "status": COMPLETED_STATUS,
    },
]


def main() -> int:
    """Run the idempotent local preview seed command."""
    settings = Settings()
    if not settings.seed_initial_login:
        print("Seed disabled: set SEED_INITIAL_LOGIN=true to seed access.")
        return 0
    try:
        _validate_enabled_seed(settings)
        _seed(settings)
    except (DatabaseConfigurationError, DatabaseOperationError, ValueError) as exc:
        print(f"Seed failed: {exc}", file=sys.stderr)
        return 1
    print("Seed complete.")
    return 0


def _validate_enabled_seed(settings: Settings) -> None:
    if not settings.local_preview:
        msg = "LOCAL_PREVIEW=true is required for preview access seeding."
        raise ValueError(msg)
    if not settings.seed_admin_email.strip():
        msg = "SEED_ADMIN_EMAIL is required when seeding is enabled."
        raise ValueError(msg)
    if not settings.seed_admin_password:
        msg = "SEED_ADMIN_PASSWORD is required when seeding is enabled."
        raise ValueError(msg)
    if not _is_preview_database(settings):
        msg = "DATABASE_URL must point to a preview/test database for seeding."
        raise ValueError(msg)


def _is_preview_database(settings: Settings) -> bool:
    if not settings.database_url:
        return True
    normalized = settings.database_url.lower()
    return "preview" in normalized or "test" in normalized


def _seed(settings: Settings) -> None:
    database = Database(settings)
    database.migrate()
    database.migrate_preview()
    now = utc_now()
    email = settings.seed_admin_email.strip().lower()
    account_params = {
        "id": SEED_ACCOUNT_ID,
        "email": email,
        "password_hash": hash_password(settings.seed_admin_password),
        "role": settings.seed_admin_role.strip() or "owner",
        "initial_login": 1,
        "created_at": now,
        "updated_at": now,
    }
    with database.connect() as conn:
        cursor = conn.cursor()
        try:
            existing = cursor.execute(
                database.bind(
                    """
                    SELECT id
                    FROM preview_account
                    WHERE email = :email
                    """,
                ),
                {"email": email},
            ).fetchone()
            if existing is None:
                cursor.execute(
                    database.bind(
                        """
                        INSERT INTO preview_account (
                            id, email, password_hash, role, initial_login,
                            created_at, updated_at
                        )
                        VALUES (
                            :id, :email, :password_hash, :role,
                            :initial_login, :created_at, :updated_at
                        )
                        """,
                    ),
                    account_params,
                )
                account_id = SEED_ACCOUNT_ID
            else:
                account_id = str(existing["id"])
                if settings.seed_admin_force_reset:
                    cursor.execute(
                        database.bind(
                            """
                            UPDATE preview_account
                            SET password_hash = :password_hash,
                                updated_at = :updated_at
                            WHERE id = :id
                            """,
                        ),
                        {
                            "id": account_id,
                            "password_hash": account_params["password_hash"],
                            "updated_at": now,
                        },
                    )
            _seed_tasks(cursor, database, account_id, now)
            conn.commit()
        except Exception as exc:
            conn.rollback()
            raise DatabaseOperationError(
                "Could not write preview seed records.",
            ) from exc


def _seed_tasks(cursor: object, database: Database, account_id: str, now: str) -> None:
    for item in SEED_TASKS:
        existing = cursor.execute(
            database.bind(
                """
                SELECT task_id
                FROM seed_task_bookkeeping
                WHERE account_id = :account_id AND seed_key = :seed_key
                """,
            ),
            {"account_id": account_id, "seed_key": item["key"]},
        ).fetchone()
        if existing is not None:
            continue
        task_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f"{account_id}:{item['key']}"))
        cursor.execute(
            database.bind(
                """
                INSERT INTO task (id, owner_id, title, status, created_at, updated_at)
                VALUES (
                    :id, :owner_id, :title, :status, :created_at, :updated_at
                )
                """,
            ),
            {
                "id": task_id,
                "owner_id": account_id,
                "title": item["title"],
                "status": item["status"],
                "created_at": now,
                "updated_at": now,
            },
        )
        cursor.execute(
            database.bind(
                """
                INSERT INTO seed_task_bookkeeping (
                    account_id, seed_key, task_id, created_at
                )
                VALUES (:account_id, :seed_key, :task_id, :created_at)
                """,
            ),
            {
                "account_id": account_id,
                "seed_key": item["key"],
                "task_id": task_id,
                "created_at": now,
            },
        )


if __name__ == "__main__":
    raise SystemExit(main())
