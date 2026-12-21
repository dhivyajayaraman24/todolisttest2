"""TASK-004 task API contract verification."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.auth import get_request_identity
from api.config import get_settings
from api.identity_provider import VerifiedIdentity
from api.main import app
from api.task_repository import COMPLETED_STATUS, OPEN_STATUS, TaskRepository


def _configure_store(monkeypatch: pytest.MonkeyPatch, db_path: Path) -> None:
    monkeypatch.setenv("LOCAL_PREVIEW", "true")
    monkeypatch.setenv("PREVIEW_SQLITE_PATH", str(db_path))
    monkeypatch.delenv("DATABASE_URL", raising=False)
    get_settings.cache_clear()


@contextmanager
def _client_for_account(account_id: str) -> Iterator[TestClient]:
    async def identity_override() -> VerifiedIdentity:
        return VerifiedIdentity(account_id=account_id)

    app.dependency_overrides[get_request_identity] = identity_override
    client = TestClient(app)
    client.cookies.set("csrf_token", "csrf-token-123")  # nosec B105
    try:
        yield client
    finally:
        app.dependency_overrides.clear()


def _csrf() -> dict[str, str]:
    return {"X-CSRF-Token": "csrf-token-123"}  # nosec B105


def test_task_api_persists_refresh_and_deletion_absence(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """feature_id=c37c35e7ab6543c8af9868e8e75fd438; task_id=TASK-004; acceptance_criterion=AC-012; verifies signed-in create, refresh persistence, explicit completion and deleted-task absence."""
    _configure_store(monkeypatch, tmp_path / "tasks.sqlite3")

    with _client_for_account("owner-account") as client:
        created = client.post(
            "/api/tasks",
            json={"title": "Prepare opening checklist"},
            headers=_csrf(),
        )
        refreshed = client.get("/api/tasks")
        completed = client.patch(
            f"/api/tasks/{created.json()['id']}",
            json={"status": COMPLETED_STATUS},
            headers=_csrf(),
        )
        deleted = client.delete(
            f"/api/tasks/{created.json()['id']}",
            headers=_csrf(),
        )
        after_delete = client.get("/api/tasks")

    assert created.status_code == 201  # nosec B101
    assert created.json()["status"] == OPEN_STATUS  # nosec B101
    assert refreshed.json() == [created.json()]  # nosec B101
    assert completed.json()["status"] == COMPLETED_STATUS  # nosec B101
    assert deleted.status_code == 204  # nosec B101
    assert deleted.text == ""  # nosec B101
    assert after_delete.json() == []  # nosec B101


def test_task_api_rejects_blank_and_client_owned_fields(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """feature_id=c37c35e7ab6543c8af9868e8e75fd438; task_id=TASK-004; acceptance_criterion=AC-012; verifies blank titles plus client-supplied owner/status fields are rejected without records."""
    _configure_store(monkeypatch, tmp_path / "tasks.sqlite3")

    with _client_for_account("owner-account") as client:
        blank = client.post(
            "/api/tasks",
            json={"title": "   "},
            headers=_csrf(),
        )
        owned = client.post(
            "/api/tasks",
            json={
                "title": "Hidden transfer",
                "owner_id": "other-account",
                "status": COMPLETED_STATUS,
            },
            headers=_csrf(),
        )
        tasks = client.get("/api/tasks")

    assert blank.status_code == 422  # nosec B101
    assert owned.status_code == 422  # nosec B101
    assert tasks.json() == []  # nosec B101


def test_absent_and_out_of_scope_mutations_are_identical_not_found(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """feature_id=c37c35e7ab6543c8af9868e8e75fd438; task_id=TASK-004; acceptance_criterion=AC-012; verifies direct cross-account PATCH/DELETE denial matches absent IDs and leaves task data unchanged."""
    _configure_store(monkeypatch, tmp_path / "tasks.sqlite3")
    repository = TaskRepository()
    repository.migrate()
    other_task = repository.create_task(
        "staff-account",
        "Close the register",
    )

    with _client_for_account("owner-account") as client:
        absent_patch = client.patch(
            "/api/tasks/not-present",
            json={"title": "Renamed"},
            headers=_csrf(),
        )
        out_patch = client.patch(
            f"/api/tasks/{other_task.id}",
            json={"title": "Renamed"},
            headers=_csrf(),
        )
        absent_delete = client.delete("/api/tasks/not-present", headers=_csrf())
        out_delete = client.delete(f"/api/tasks/{other_task.id}", headers=_csrf())

    unchanged = repository.list_tasks("staff-account")

    assert absent_patch.status_code == 404  # nosec B101
    assert out_patch.status_code == absent_patch.status_code  # nosec B101
    assert out_patch.json() == absent_patch.json()  # nosec B101
    assert absent_delete.status_code == 404  # nosec B101
    assert out_delete.status_code == absent_delete.status_code  # nosec B101
    assert unchanged == [other_task]  # nosec B101


def test_cookie_writes_require_csrf_and_reveal_no_task_data(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """feature_id=c37c35e7ab6543c8af9868e8e75fd438; task_id=TASK-004; acceptance_criterion=AC-012; verifies CSRF denial returns no task content and leaves records unchanged."""
    _configure_store(monkeypatch, tmp_path / "tasks.sqlite3")
    repository = TaskRepository()
    repository.migrate()
    task = repository.create_task("owner-account", "Count petty cash")

    with _client_for_account("owner-account") as client:
        denied = client.patch(
            f"/api/tasks/{task.id}",
            json={"title": "Leaked title should not persist"},
        )

    unchanged = repository.list_tasks("owner-account")

    assert denied.status_code == 403  # nosec B101
    assert "Count petty cash" not in denied.text  # nosec B101
    assert unchanged == [task]  # nosec B101
