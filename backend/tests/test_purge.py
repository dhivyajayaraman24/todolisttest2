"""TASK-004 purge eligibility and audit verification."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from api.config import Settings, get_settings
from api.preview_auth import hash_password
from api.purge_account_tasks import purge_account_tasks
from api.task_repository import TaskRepository, utc_now


def _configure_purge(monkeypatch: pytest.MonkeyPatch, db_path: Path) -> Settings:
    monkeypatch.setenv("LOCAL_PREVIEW", "true")
    monkeypatch.setenv("PREVIEW_SQLITE_PATH", str(db_path))
    monkeypatch.setenv("AUTHORIZED_PURGE_OPERATORS", "ops@example.com")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    get_settings.cache_clear()
    return Settings()


def _disabled_preview_account(db_path: Path, account_id: str) -> None:
    now = utc_now()
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            UPDATE preview_account
            SET disabled_at = ?
            WHERE id = ?
            """,
            (now, account_id),
        )
        conn.commit()


def test_purge_requires_authorized_operator_and_records_content_free_audit(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """feature_id=c37c35e7ab6543c8af9868e8e75fd438; task_id=TASK-004; acceptance_criterion=AC-012; verifies denied purge leaves tasks unchanged and audit stores no task content."""
    db_path = tmp_path / "purge.sqlite3"
    settings = _configure_purge(monkeypatch, db_path)
    repository = TaskRepository()
    repository.migrate()
    task = repository.create_task("target-account", "Archive payroll notes")

    outcome = purge_account_tasks(
        settings=settings,
        operator_id="intruder@example.com",
        target_account_id="target-account",
        disabled_confirmed=True,
        recovery_window_elapsed=True,
        checklist_evidence="approval-42",
    )

    with sqlite3.connect(db_path) as conn:
        columns = {row[1] for row in conn.execute("PRAGMA table_info(purge_audit)")}
        audit_rows = conn.execute(
            "SELECT operator_id, target_account_id, outcome FROM purge_audit",
        ).fetchall()

    assert outcome == "denied"  # nosec B101
    assert repository.list_tasks("target-account") == [task]  # nosec B101
    assert "title" not in columns  # nosec B101
    assert "Archive payroll notes" not in str(audit_rows)  # nosec B101
    assert audit_rows == [  # nosec B101
        ("intruder@example.com", "target-account", "denied"),
    ]


def test_purge_requires_disabled_account_recovery_window_and_evidence(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """feature_id=c37c35e7ab6543c8af9868e8e75fd438; task_id=TASK-004; acceptance_criterion=AC-012; verifies purge eligibility, audit outcomes and disabled-account task removal."""
    db_path = tmp_path / "purge.sqlite3"
    settings = _configure_purge(monkeypatch, db_path)
    repository = TaskRepository()
    repository.migrate()
    repository.database.migrate_preview()
    task = repository.create_task("target-account", "Shred expired forms")
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO preview_account (
                id, email, password_hash, role, initial_login,
                created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "target-account",
                "departed@example.com",
                hash_password("unused-password"),  # nosec B106
                "staff",
                0,
                utc_now(),
                utc_now(),
            ),
        )
        conn.commit()

    missing_window = purge_account_tasks(
        settings=settings,
        operator_id="ops@example.com",
        target_account_id="target-account",
        disabled_confirmed=True,
        recovery_window_elapsed=False,
        checklist_evidence="approval-42",
    )
    _disabled_preview_account(db_path, "target-account")
    purged = purge_account_tasks(
        settings=settings,
        operator_id="ops@example.com",
        target_account_id="target-account",
        disabled_confirmed=True,
        recovery_window_elapsed=True,
        checklist_evidence="approval-42",
    )

    with sqlite3.connect(db_path) as conn:
        outcomes = [
            row[0]
            for row in conn.execute("SELECT outcome FROM purge_audit ORDER BY rowid")
        ]

    assert missing_window == "ineligible"  # nosec B101
    assert repository.list_tasks("target-account") == []  # nosec B101
    assert purged == "purged"  # nosec B101
    assert task.title not in str(outcomes)  # nosec B101
    assert outcomes == ["ineligible", "purged"]  # nosec B101
