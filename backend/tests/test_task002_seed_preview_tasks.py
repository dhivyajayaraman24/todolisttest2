"""TASK-002 seed, preview login, task store and purge tests."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from fastapi.testclient import TestClient

from api.config import Settings, get_settings
from api.main import app
from api.purge_account_tasks import purge_account_tasks
from api.seed_demo_access import main as seed_main
from api.task_repository import COMPLETED_STATUS, OPEN_STATUS, TaskRepository

WORKSPACE_ROOT = Path(__file__).resolve().parents[2]


def _configure_seed(monkeypatch, db_path: Path) -> None:
    monkeypatch.setenv("LOCAL_PREVIEW", "true")
    monkeypatch.setenv("PREVIEW_SQLITE_PATH", str(db_path))
    monkeypatch.setenv("SEED_INITIAL_LOGIN", "true")
    monkeypatch.setenv("SEED_ADMIN_EMAIL", "manager@example.com")
    monkeypatch.setenv(  # nosec B105
        "SEED_ADMIN_PASSWORD",
        "correct horse battery staple",
    )
    monkeypatch.setenv("SEED_ADMIN_ROLE", "owner")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    get_settings.cache_clear()


def _csrf(response) -> str:
    return response.cookies["csrf_token"]


def test_seed_is_idempotent_and_preserves_existing_password(
    monkeypatch,
    tmp_path,
) -> None:
    """feature_id=c37c35e7ab6543c8af9868e8e75fd438; task_id=TASK-002; acceptance_criterion=AC-004; verifies seed creates one login plus realistic open/completed tasks and reruns do not duplicate or reset password."""
    db_path = tmp_path / "preview.sqlite3"
    _configure_seed(monkeypatch, db_path)

    assert seed_main() == 0  # nosec B101
    with sqlite3.connect(db_path) as conn:
        first_hash = conn.execute(
            "SELECT password_hash FROM preview_account",
        ).fetchone()[0]

    assert seed_main() == 0  # nosec B101

    with sqlite3.connect(db_path) as conn:
        account_count = conn.execute("SELECT COUNT(*) FROM preview_account").fetchone()
        task_rows = conn.execute(
            "SELECT title, status FROM task ORDER BY title",
        ).fetchall()
        second_hash = conn.execute(
            "SELECT password_hash FROM preview_account",
        ).fetchone()[0]

    assert account_count[0] == 1  # nosec B101
    assert second_hash == first_hash  # nosec B101
    assert sorted(status for _, status in task_rows) == [  # nosec B101
        COMPLETED_STATUS,
        OPEN_STATUS,
        OPEN_STATUS,
    ]
    assert {title for title, _ in task_rows} == {  # nosec B101
        "Confirm next week's opening hours",
        "Review the supplier invoice",
        "Send the stock order",
    }
    assert all(  # nosec B101
        "sample" not in title.lower()
        and "demo" not in title.lower()
        and "preview" not in title.lower()
        for title, _ in task_rows
    )


def test_preview_login_and_task_mutations_use_seeded_owner(
    monkeypatch,
    tmp_path,
) -> None:
    """feature_id=c37c35e7ab6543c8af9868e8e75fd438; task_id=TASK-002; acceptance_criterion=AC-005; verifies seeded credentials sign in with the password helper and tasks can be renamed, completed, reopened, deleted and added."""
    db_path = tmp_path / "preview.sqlite3"
    _configure_seed(monkeypatch, db_path)
    assert seed_main() == 0  # nosec B101
    client = TestClient(app)

    login = client.post(
        "/api/preview/login",
        json={
            "email": "manager@example.com",
            "password": "correct horse battery staple",  # nosec B105
        },
    )
    csrf_token = _csrf(login)
    tasks = client.get("/api/tasks").json()
    target = next(task for task in tasks if task["status"] == OPEN_STATUS)

    renamed = client.patch(
        f"/api/tasks/{target['id']}",
        json={"title": "Review the updated supplier invoice"},
        headers={"X-CSRF-Token": csrf_token},
    )
    completed = client.patch(
        f"/api/tasks/{target['id']}",
        json={"status": COMPLETED_STATUS},
        headers={"X-CSRF-Token": csrf_token},
    )
    reopened = client.patch(
        f"/api/tasks/{target['id']}",
        json={"status": OPEN_STATUS},
        headers={"X-CSRF-Token": csrf_token},
    )
    created = client.post(
        "/api/tasks",
        json={"title": "Call the bakery"},
        headers={"X-CSRF-Token": csrf_token},
    )
    deleted = client.delete(
        f"/api/tasks/{created.json()['id']}",
        headers={"X-CSRF-Token": csrf_token},
    )

    assert login.status_code == 200  # nosec B101
    assert renamed.json()["title"] == "Review the updated supplier invoice"  # nosec B101
    assert completed.json()["status"] == COMPLETED_STATUS  # nosec B101
    assert reopened.json()["status"] == OPEN_STATUS  # nosec B101
    assert created.status_code == 201  # nosec B101
    assert deleted.status_code == 204  # nosec B101


def test_seed_uses_one_sqlite_store_and_reports_failures(
    monkeypatch,
    tmp_path,
) -> None:
    """feature_id=c37c35e7ab6543c8af9868e8e75fd438; task_id=TASK-002; acceptance_criterion=AC-006; verifies seed and app records share the SQLite fallback and database failures return a nonzero command result."""
    db_path = tmp_path / "preview.sqlite3"
    _configure_seed(monkeypatch, db_path)

    assert seed_main() == 0  # nosec B101
    with sqlite3.connect(db_path) as conn:
        account_count = conn.execute("SELECT COUNT(*) FROM preview_account").fetchone()
        task_count = conn.execute("SELECT COUNT(*) FROM task").fetchone()

    blocker = tmp_path / "not-a-directory"
    blocker.write_text("occupied", encoding="utf-8")
    monkeypatch.setenv("PREVIEW_SQLITE_PATH", str(blocker / "db.sqlite3"))
    get_settings.cache_clear()

    assert account_count[0] == 1  # nosec B101
    assert task_count[0] == 3  # nosec B101
    assert seed_main() == 1  # nosec B101


def test_manifest_seed_and_credentials_route_are_gated(
    monkeypatch,
    tmp_path,
) -> None:
    """feature_id=c37c35e7ab6543c8af9868e8e75fd438; task_id=TASK-002; acceptance_criterion=AC-007; verifies BuildIQ seed manifest, credential route gating and no generated UI call to the credentials route."""
    manifest = json.loads(
        (WORKSPACE_ROOT / "buildiq.preview.json").read_text(encoding="utf-8"),
    )
    source = list((WORKSPACE_ROOT / "frontend/src").glob("*.jsx"))
    source += list((WORKSPACE_ROOT / "frontend/src").glob("*.js"))
    frontend_source = "\n".join(path.read_text(encoding="utf-8") for path in source)
    _configure_seed(monkeypatch, tmp_path / "preview.sqlite3")
    monkeypatch.setenv("SHOW_LOGIN_CREDENTIALS", "false")
    get_settings.cache_clear()
    client = TestClient(app)

    hidden = client.get("/api/preview/login-credentials")
    monkeypatch.setenv("SHOW_LOGIN_CREDENTIALS", "true")
    get_settings.cache_clear()
    visible = client.get("/api/preview/login-credentials")

    assert manifest["seed"] == {  # nosec B101
        "enabled": True,
        "command": "python -m api.seed_demo_access",
        "workdir": "backend",
        "showLoginCredentials": False,
    }
    assert manifest["showLoginCredentials"] is False  # nosec B101
    assert "login-credentials" not in frontend_source  # nosec B101
    assert hidden.status_code == 404  # nosec B101
    assert visible.status_code == 200  # nosec B101
    assert visible.headers["cache-control"] == "no-store"  # nosec B101


def test_operator_purge_respects_eligibility_and_keeps_content_free_audit(
    monkeypatch,
    tmp_path,
) -> None:
    """feature_id=c37c35e7ab6543c8af9868e8e75fd438; task_id=TASK-002; acceptance_criterion=AC-008; verifies eligible purge removes only target tasks and ineligible purge keeps records with content-free audit rows."""
    db_path = tmp_path / "preview.sqlite3"
    monkeypatch.setenv("LOCAL_PREVIEW", "true")
    monkeypatch.setenv("PREVIEW_SQLITE_PATH", str(db_path))
    monkeypatch.setenv("AUTHORIZED_PURGE_OPERATORS", "ops@example.com")
    get_settings.cache_clear()
    settings = Settings()
    repository = TaskRepository()
    repository.migrate()
    repository.create_task("target-account", "Rotate counter display")
    repository.create_task("other-account", "Order till paper")

    ineligible = purge_account_tasks(
        settings=settings,
        operator_id="ops@example.com",
        target_account_id="target-account",
        disabled_confirmed=True,
        recovery_window_elapsed=False,
        checklist_evidence="approval-123",
    )
    eligible = purge_account_tasks(
        settings=settings,
        operator_id="ops@example.com",
        target_account_id="target-account",
        disabled_confirmed=True,
        recovery_window_elapsed=True,
        checklist_evidence="approval-123",
    )

    with sqlite3.connect(db_path) as conn:
        target_tasks = conn.execute(
            "SELECT COUNT(*) FROM task WHERE owner_id = 'target-account'",
        ).fetchone()[0]
        other_tasks = conn.execute(
            "SELECT COUNT(*) FROM task WHERE owner_id = 'other-account'",
        ).fetchone()[0]
        audit_columns = {
            item[1] for item in conn.execute("PRAGMA table_info(purge_audit)")
        }
        outcomes = [
            row[0]
            for row in conn.execute("SELECT outcome FROM purge_audit ORDER BY rowid")
        ]

    assert ineligible == "ineligible"  # nosec B101
    assert eligible == "purged"  # nosec B101
    assert target_tasks == 0  # nosec B101
    assert other_tasks == 1  # nosec B101
    assert outcomes == ["ineligible", "purged"]  # nosec B101
    assert "title" not in audit_columns  # nosec B101
