"""TASK-004 managed-auth defensive verification."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import HTTPException, Request
from fastapi.testclient import TestClient

from api.auth import get_request_identity
from api.config import Settings, get_settings
from api.identity_provider import (
    CallbackExchange,
    CallbackStatus,
    IdentityVerificationError,
    VerifiedIdentity,
)
from api.main import app
from api.task_repository import TaskRepository

TEST_CSRF_VALUE = "managed-csrf-value"
HOSTED_PREVIEW_REJECTED_VALUE = "hosted-preview-rejected-value"


class ManagedProviderDouble:
    """Provider double for invitation and live-session behavior."""

    def __init__(self) -> None:
        self.requested_links: list[str] = []
        self.exchanges: dict[str, CallbackExchange] = {
            "valid": CallbackExchange(
                status=CallbackStatus.ESTABLISHED,
                account_id="owner-account",
                session_id="managed-session",
                csrf_token=TEST_CSRF_VALUE,
            ),
            "expired": CallbackExchange(status=CallbackStatus.EXPIRED),
            "used": CallbackExchange(status=CallbackStatus.USED),
        }
        self.identity: VerifiedIdentity | None = VerifiedIdentity(
            account_id="owner-account",
        )
        self.fail_identity = False

    async def request_fresh_link(self, email: str) -> None:
        self.requested_links.append(email)

    async def exchange_callback_proof(self, proof: str) -> CallbackExchange:
        return self.exchanges.get(
            proof,
            CallbackExchange(status=CallbackStatus.INVALID),
        )

    async def verify_session(self, session_id: str) -> VerifiedIdentity | None:
        if self.fail_identity:
            raise IdentityVerificationError
        if session_id != "managed-session":
            return None
        return self.identity


def _request_with_session(settings: Settings) -> Request:
    return Request(
        {
            "type": "http",
            "method": "GET",
            "path": "/api/tasks",
            "headers": [
                (
                    b"cookie",
                    f"{settings.auth_cookie_name}=managed-session".encode(),
                ),
            ],
        },
    )


def test_invitation_callback_covers_valid_expired_used_and_replacement(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """feature_id=c37c35e7ab6543c8af9868e8e75fd438; task_id=TASK-004; acceptance_criterion=AC-012; verifies valid, expired and used proofs plus generic replacement-link recovery."""
    monkeypatch.delenv("LOCAL_PREVIEW", raising=False)
    get_settings.cache_clear()
    provider = ManagedProviderDouble()
    previous_provider = getattr(app.state, "identity_provider", None)
    app.state.identity_provider = provider
    try:
        client = TestClient(app)

        valid = client.get("/api/auth/callback?proof=valid", follow_redirects=False)
        expired = client.get("/api/auth/callback?proof=expired", follow_redirects=False)
        used = client.get("/api/auth/callback?proof=used", follow_redirects=False)
        replacement = client.post(
            "/api/auth/link",
            json={"email": "OWNER@example.com"},
        )
        uninvited = client.post(
            "/api/auth/link",
            json={"email": "outside@example.com"},
        )

        assert valid.status_code == 303  # nosec B101
        assert valid.cookies["managed_session"] == "managed-session"  # nosec B101
        assert expired.headers["location"].endswith("?signin=expired")  # nosec B101
        assert used.headers["location"].endswith("?signin=fresh_link_required")  # nosec B101
        assert replacement.json() == uninvited.json()  # nosec B101
        assert provider.requested_links == [  # nosec B101
            "owner@example.com",
            "outside@example.com",
        ]
    finally:
        app.state.identity_provider = previous_provider


@pytest.mark.anyio
async def test_disabled_session_and_identity_outage_fail_closed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """feature_id=c37c35e7ab6543c8af9868e8e75fd438; task_id=TASK-004; acceptance_criterion=AC-012; verifies disabled managed sessions are rejected and provider outages fail closed."""
    monkeypatch.delenv("LOCAL_PREVIEW", raising=False)
    get_settings.cache_clear()
    settings = Settings()
    provider = ManagedProviderDouble()
    request = _request_with_session(settings)

    provider.identity = None
    with pytest.raises(HTTPException) as disabled:
        await get_request_identity(request, provider, settings)

    provider.identity = VerifiedIdentity(account_id="owner-account")
    provider.fail_identity = True
    with pytest.raises(HTTPException) as outage:
        await get_request_identity(request, provider, settings)

    assert disabled.value.status_code == 401  # nosec B101
    assert outage.value.status_code == 503  # nosec B101


def test_signed_out_and_cross_role_access_reveal_no_task_data(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """feature_id=c37c35e7ab6543c8af9868e8e75fd438; task_id=TASK-004; acceptance_criterion=AC-012; verifies signed-out, owner-to-staff and staff-to-owner direct denials reveal no task data."""
    monkeypatch.setenv("LOCAL_PREVIEW", "true")
    monkeypatch.setenv("PREVIEW_SQLITE_PATH", str(tmp_path / "auth.sqlite3"))
    monkeypatch.delenv("DATABASE_URL", raising=False)
    get_settings.cache_clear()
    repository = TaskRepository()
    repository.migrate()
    owner_task = repository.create_task("owner-account", "Owner cash count")
    staff_task = repository.create_task("staff-account", "Staff order check")
    client = TestClient(app)

    signed_out = client.get("/api/tasks")

    async def owner_identity() -> VerifiedIdentity:
        return VerifiedIdentity(account_id="owner-account")

    async def staff_identity() -> VerifiedIdentity:
        return VerifiedIdentity(account_id="staff-account")

    try:
        app.dependency_overrides[get_request_identity] = owner_identity
        client.cookies.set("csrf_token", TEST_CSRF_VALUE)
        owner_to_staff = client.patch(
            f"/api/tasks/{staff_task.id}",
            json={"status": "completed"},
            headers={"X-CSRF-Token": TEST_CSRF_VALUE},
        )
        app.dependency_overrides[get_request_identity] = staff_identity
        staff_to_owner = client.delete(
            f"/api/tasks/{owner_task.id}",
            headers={"X-CSRF-Token": TEST_CSRF_VALUE},
        )
    finally:
        app.dependency_overrides.clear()

    assert signed_out.status_code == 401  # nosec B101
    assert owner_to_staff.status_code == 404  # nosec B101
    assert staff_to_owner.status_code == 404  # nosec B101
    assert "Staff order check" not in owner_to_staff.text  # nosec B101
    assert "Owner cash count" not in staff_to_owner.text  # nosec B101
    assert repository.list_tasks("owner-account") == [owner_task]  # nosec B101
    assert repository.list_tasks("staff-account") == [staff_task]  # nosec B101


def test_hosted_runtime_has_no_preview_login_or_credentials(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """feature_id=c37c35e7ab6543c8af9868e8e75fd438; task_id=TASK-004; acceptance_criterion=AC-012; verifies hosted routes cannot invoke preview login or credential disclosure."""
    monkeypatch.setenv("LOCAL_PREVIEW", "false")
    monkeypatch.setenv("SHOW_LOGIN_CREDENTIALS", "true")
    get_settings.cache_clear()
    client = TestClient(app)

    login = client.post(
        "/api/preview/login",
        json={
            "email": "owner@example.com",
            "password": HOSTED_PREVIEW_REJECTED_VALUE,
        },
    )
    credentials = client.get("/api/preview/login-credentials")

    assert login.status_code == 404  # nosec B101
    assert credentials.status_code == 404  # nosec B101
