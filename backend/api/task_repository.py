"""Owner-scoped task persistence."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from .db import Database, get_database

OPEN_STATUS = "open"
COMPLETED_STATUS = "completed"
ALLOWED_STATUSES = {OPEN_STATUS, COMPLETED_STATUS}


@dataclass(frozen=True)
class TaskRecord:
    """A task row safe to return to the owning account."""

    id: str
    title: str
    status: str


def utc_now() -> str:
    """Return an ISO timestamp for portable SQLite/PostgreSQL storage."""
    return datetime.now(UTC).isoformat()


def normalize_title(title: str) -> str:
    """Return a trimmed nonblank title or raise ValueError."""
    normalized = title.strip()
    if not normalized:
        msg = "Title must not be blank."
        raise ValueError(msg)
    return normalized


class TaskRepository:
    """Data-access layer for owner-scoped task operations."""

    def __init__(self, database: Database | None = None) -> None:
        self.database = database or get_database()

    def migrate(self) -> None:
        """Apply required schema."""
        self.database.migrate()

    def list_tasks(self, owner_id: str) -> list[TaskRecord]:
        """Return tasks visible to one owner only."""
        sql = self.database.bind(
            """
            SELECT id, title, status
            FROM task
            WHERE owner_id = :owner_id
            ORDER BY created_at, id
            """,
        )
        with self.database.connect() as conn:
            rows = conn.execute(sql, {"owner_id": owner_id}).fetchall()
        return [_task_from_row(row) for row in rows]

    def create_task(
        self,
        owner_id: str,
        title: str,
        task_id: str | None = None,
        status: str = OPEN_STATUS,
    ) -> TaskRecord:
        """Create a task for the verified owner."""
        normalized = normalize_title(title)
        if status not in ALLOWED_STATUSES:
            msg = "Unsupported task status."
            raise ValueError(msg)
        row_id = task_id or str(uuid.uuid4())
        now = utc_now()
        params = {
            "id": row_id,
            "owner_id": owner_id,
            "title": normalized,
            "status": status,
            "created_at": now,
            "updated_at": now,
        }
        sql = self.database.bind(
            """
            INSERT INTO task (id, owner_id, title, status, created_at, updated_at)
            VALUES (:id, :owner_id, :title, :status, :created_at, :updated_at)
            """,
        )
        with self.database.connect() as conn:
            conn.execute(sql, params)
            conn.commit()
        return TaskRecord(id=row_id, title=normalized, status=status)

    def update_task(
        self,
        owner_id: str,
        task_id: str,
        title: str | None = None,
        status: str | None = None,
    ) -> TaskRecord | None:
        """Set explicit task values for the owning account."""
        params: dict[str, Any] = {
            "owner_id": owner_id,
            "task_id": task_id,
            "updated_at": utc_now(),
        }
        if title is not None:
            params["title"] = normalize_title(title)
        if status is not None:
            if status not in ALLOWED_STATUSES:
                msg = "Unsupported task status."
                raise ValueError(msg)
            params["status"] = status
        if title is None and status is None:
            msg = "At least one task field is required."
            raise ValueError(msg)
        sql = self.database.bind(_update_sql(title is not None, status is not None))
        select_sql = self.database.bind(
            """
            SELECT id, title, status
            FROM task
            WHERE id = :task_id AND owner_id = :owner_id
            """,
        )
        with self.database.connect() as conn:
            cursor = conn.execute(sql, params)
            if cursor.rowcount == 0:
                conn.rollback()
                return None
            row = conn.execute(select_sql, params).fetchone()
            conn.commit()
        return _task_from_row(row) if row is not None else None

    def delete_task(self, owner_id: str, task_id: str) -> bool:
        """Delete only the owner's matching task."""
        sql = self.database.bind(
            "DELETE FROM task WHERE id = :task_id AND owner_id = :owner_id",
        )
        with self.database.connect() as conn:
            cursor = conn.execute(
                sql,
                {"task_id": task_id, "owner_id": owner_id},
            )
            conn.commit()
        return cursor.rowcount > 0


def _task_from_row(row: Any) -> TaskRecord:
    return TaskRecord(
        id=str(row["id"]),
        title=str(row["title"]),
        status=str(row["status"]),
    )


def _update_sql(has_title: bool, has_status: bool) -> str:
    if has_title and has_status:
        return """
            UPDATE task
            SET title = :title, status = :status, updated_at = :updated_at
            WHERE id = :task_id AND owner_id = :owner_id
            """
    if has_title:
        return """
            UPDATE task
            SET title = :title, updated_at = :updated_at
            WHERE id = :task_id AND owner_id = :owner_id
            """
    return """
            UPDATE task
            SET status = :status, updated_at = :updated_at
            WHERE id = :task_id AND owner_id = :owner_id
            """
