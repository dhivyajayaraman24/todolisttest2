"""TASK-001 scaffold and invitation sign-in tests."""

from __future__ import annotations

import pytest
from fastapi import HTTPException, Request, Response
from fastapi.testclient import TestClient

from api.auth import get_request_identity, require_csrf
from api.config import Settings
from api.identity_provider import (
    CallbackExchange,
    CallbackStatus,
    IdentityVerificationError,
    ManagedIdentityProvider,
    VerifiedIdentity,
)
from api.main import app


class FakeProvider:
    """Small provider double that records each session verification."""

    def __init__(self) -> None:
        self.requested_links: list[str] = []
        self.verified_sessions: list[str] = []
        self.callback = CallbackExchange(
            status=CallbackStatus.ESTABLISHED,
            account_id="provider-account-123",
            session_id="provider-session-123",
            csrf_token="csrf-token-123",  # nosec B106
        )
        self.identity: VerifiedIdentity | None = VerifiedIdentity(
            account_id="provider-account-123",
        )
        self.verify_error = False

    async def request_fresh_link(self, email: str) -> None:
        self.requested_links.append(email)

    async def exchange_callback_proof(self, proof: str) -> CallbackExchange:
        if proof == "bad":
            return CallbackExchange(status=CallbackStatus.EXPIRED)
        return self.callback

    async def verify_session(self, session_id: str) -> VerifiedIdentity | None:
        self.verified_sessions.append(session_id)
        if self.verify_error:
            raise IdentityVerificationError
        return self.identity


def _client_with_provider(provider: FakeProvider) -> TestClient:
    app.state.identity_provider = provider
    return TestClient(app)


def test_health_route_responds_without_private_data() -> None:
    """feature_id=c37c35e7ab6543c8af9868e8e75fd438; task_id=TASK-001; acceptance_criterion=AC-001; verifies /api/health readiness contract."""
    response = TestClient(app).get("/api/health")

    assert response.status_code == 200  # nosec B101
    assert response.json() == {"status": "ok"}  # nosec B101


def test_fresh_link_acknowledges_valid_email_generically() -> None:
    """feature_id=c37c35e7ab6543c8af9868e8e75fd438; task_id=TASK-001; acceptance_criterion=AC-003; verifies valid link requests receive generic acknowledgement."""
    provider = FakeProvider()
    client = _client_with_provider(provider)

    response = client.post("/api/auth/link", json={"email": "USER@example.com"})

    assert response.status_code == 200  # nosec B101
    assert response.json() == {  # nosec B101
        "ok": True,
        "message": "If this address can sign in, a fresh link will arrive shortly.",
    }
    assert provider.requested_links == ["user@example.com"]  # nosec B101


def test_callback_sets_secure_session_cookies_on_provider_success() -> None:
    """feature_id=c37c35e7ab6543c8af9868e8e75fd438; task_id=TASK-001; acceptance_criterion=AC-002; verifies unused provider proof establishes a session cookie."""
    provider = FakeProvider()
    client = _client_with_provider(provider)

    response = client.get("/api/auth/callback?proof=ok", follow_redirects=False)

    assert response.status_code == 303  # nosec B101
    assert response.headers["location"] == "http://localhost:5173"  # nosec B101
    assert response.cookies["managed_session"] == "provider-session-123"  # nosec B101
    assert response.cookies["csrf_token"] == "csrf-token-123"  # nosec B101


def test_callback_redirects_to_fresh_link_guidance_on_invalid_proof() -> None:
    """feature_id=c37c35e7ab6543c8af9868e8e75fd438; task_id=TASK-001; acceptance_criterion=AC-002; verifies expired proof does not establish a session."""
    provider = FakeProvider()
    client = _client_with_provider(provider)

    response = client.get("/api/auth/callback?proof=bad", follow_redirects=False)

    assert response.status_code == 303  # nosec B101
    assert response.headers["location"].endswith("?signin=expired")  # nosec B101
    assert "managed_session" not in response.cookies  # nosec B101


@pytest.mark.anyio
async def test_identity_dependency_checks_provider_each_time() -> None:
    """feature_id=c37c35e7ab6543c8af9868e8e75fd438; task_id=TASK-001; acceptance_criterion=AC-002; verifies task identity uses live provider checks."""
    provider = FakeProvider()
    settings = Settings()
    request = Request(
        {
            "type": "http",
            "method": "GET",
            "path": "/api/tasks",
            "headers": [
                (
                    b"cookie",
                    f"{settings.auth_cookie_name}=provider-session-123".encode(),
                ),
            ],
        },
    )

    first = await get_request_identity(request, provider, settings)
    second = await get_request_identity(request, provider, settings)

    assert first.account_id == "provider-account-123"  # nosec B101
    assert second.account_id == "provider-account-123"  # nosec B101
    assert provider.verified_sessions == [  # nosec B101
        "provider-session-123",
        "provider-session-123",
    ]


@pytest.mark.anyio
async def test_identity_dependency_distinguishes_auth_and_provider_failure() -> None:
    """feature_id=c37c35e7ab6543c8af9868e8e75fd438; task_id=TASK-001; acceptance_criterion=AC-002; verifies inactive sessions are 401 and temporary failures are 503."""
    provider = FakeProvider()
    settings = Settings()
    request = Request(
        {
            "type": "http",
            "method": "GET",
            "path": "/api/tasks",
            "headers": [
                (
                    b"cookie",
                    f"{settings.auth_cookie_name}=provider-session-123".encode(),
                ),
            ],
        },
    )

    provider.identity = None
    with pytest.raises(HTTPException) as inactive:
        await get_request_identity(request, provider, settings)

    provider.verify_error = True
    with pytest.raises(HTTPException) as temporary:
        await get_request_identity(request, provider, settings)

    assert inactive.value.status_code == 401  # nosec B101
    assert temporary.value.status_code == 503  # nosec B101


@pytest.mark.anyio
async def test_csrf_dependency_accepts_matching_double_submit_token() -> None:
    """feature_id=c37c35e7ab6543c8af9868e8e75fd438; task_id=TASK-001; acceptance_criterion=AC-002; verifies cookie-authenticated writes require CSRF tokens."""
    settings = Settings()
    request = Request(
        {
            "type": "http",
            "method": "POST",
            "path": "/api/tasks",
            "headers": [
                (
                    b"cookie",
                    f"{settings.csrf_cookie_name}=csrf-token-123".encode(),
                ),
                (b"x-csrf-token", b"csrf-token-123"),
            ],
        },
    )

    assert await require_csrf(request, Response(), settings) is None  # nosec B101


@pytest.mark.anyio
async def test_identity_provider_without_configuration_does_not_simulate_auth() -> None:
    """feature_id=c37c35e7ab6543c8af9868e8e75fd438; task_id=TASK-001; acceptance_criterion=AC-002; verifies no local proof or session simulation exists without a provider."""
    provider = ManagedIdentityProvider(Settings())

    await provider.request_fresh_link("invited@example.com")
    exchange = await provider.exchange_callback_proof("valid-invitation-proof")

    assert exchange.status is CallbackStatus.TEMPORARY_FAILURE  # nosec B101
    with pytest.raises(IdentityVerificationError):
        await provider.verify_session("provider-session-123")
