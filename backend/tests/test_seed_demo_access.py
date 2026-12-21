"""TASK-004 preview seed verification."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.config import get_settings
from api.main import app
from api.seed_demo_access import main as seed_main

SEED_LOGIN_FIXTURE = "seeded-login-fixture"


def _configure_seed(
    monkeypatch: pytest.MonkeyPatch,
    db_path: Path,
    *,
    use_database_url: bool,
) -> None:
    monkeypatch.setenv("LOCAL_PREVIEW", "true")
    monkeypatch.setenv("SEED_INITIAL_LOGIN", "true")
    monkeypatch.setenv("SEED_ADMIN_EMAIL", "manager@example.com")
    monkeypatch.setenv("SEED_ADMIN_PASSWORD", SEED_LOGIN_FIXTURE)
    monkeypatch.setenv("SEED_ADMIN_ROLE", "owner")
    if use_database_url:
        monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
        monkeypatch.setenv("PREVIEW_SQLITE_PATH", str(db_path.with_suffix(".unused")))
    else:
        monkeypatch.delenv("DATABASE_URL", raising=False)
        monkeypatch.setenv("PREVIEW_SQLITE_PATH", str(db_path))
    get_settings.cache_clear()


def _row_counts(db_path: Path) -> tuple[int, int, int]:
    with sqlite3.connect(db_path) as conn:
        account_count = conn.execute(
            "SELECT COUNT(*) FROM preview_account",
        ).fetchone()[0]
        task_count = conn.execute("SELECT COUNT(*) FROM task").fetchone()[0]
        seed_count = conn.execute(
            "SELECT COUNT(*) FROM seed_task_bookkeeping",
        ).fetchone()[0]
    return account_count, task_count, seed_count


@pytest.mark.parametrize("use_database_url", [False, True])
def test_preview_seed_is_idempotent_in_both_database_modes(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    use_database_url: bool,
) -> None:
    """feature_id=c37c35e7ab6543c8af9868e8e75fd438; task_id=TASK-004; acceptance_criterion=AC-012; verifies preview seed idempotency with SQLite fallback and configured database URL modes."""
    db_path = tmp_path / "preview-test.sqlite3"
    _configure_seed(monkeypatch, db_path, use_database_url=use_database_url)

    assert seed_main() == 0  # nosec B101
    first_counts = _row_counts(db_path)
    assert seed_main() == 0  # nosec B101
    second_counts = _row_counts(db_path)

    assert first_counts == (1, 3, 3)  # nosec B101
    assert second_counts == first_counts  # nosec B101


def test_seeded_preview_login_uses_same_store_for_task_api(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """feature_id=c37c35e7ab6543c8af9868e8e75fd438; task_id=TASK-004; acceptance_criterion=AC-012; verifies seeded credentials use the shared database connection and task API."""
    db_path = tmp_path / "preview-test.sqlite3"
    _configure_seed(monkeypatch, db_path, use_database_url=False)
    assert seed_main() == 0  # nosec B101
    client = TestClient(app)

    login = client.post(
        "/api/preview/login",
        json={
            "email": "manager@example.com",
            "password": SEED_LOGIN_FIXTURE,
        },
    )
    tasks = client.get("/api/tasks")

    assert login.status_code == 200  # nosec B101
    assert login.cookies.get("managed_session")  # nosec B101
    assert tasks.status_code == 200  # nosec B101
    assert {task["title"] for task in tasks.json()} == {  # nosec B101
        "Confirm next week's opening hours",
        "Review the supplier invoice",
        "Send the stock order",
    }
