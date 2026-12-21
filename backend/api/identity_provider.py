"""Backend-only identity provider adapter.

The concrete managed provider is still an architecture open question. This
adapter keeps the public app contract stable while isolating provider calls,
timeouts and sanitized failure handling behind FastAPI.
"""

from __future__ import annotations

import secrets
from dataclasses import dataclass
from enum import Enum
from typing import Any
from urllib.parse import urljoin

import httpx

from .config import Settings


class CallbackStatus(str, Enum):
    """Provider callback exchange outcomes safe for app decisions."""

    ESTABLISHED = "established"
    INVALID = "invalid"
    EXPIRED = "expired"
    USED = "used"
    TEMPORARY_FAILURE = "temporary_failure"


class IdentityVerificationError(Exception):
    """Raised when the provider cannot currently verify a session."""


@dataclass(frozen=True)
class CallbackExchange:
    """Result of exchanging a provider proof for a session."""

    status: CallbackStatus
    account_id: str | None = None
    session_id: str | None = None
    csrf_token: str | None = None


@dataclass(frozen=True)
class VerifiedIdentity:
    """Stable identity returned only after live provider verification."""

    account_id: str


class ManagedIdentityProvider:
    """Backend-only boundary for managed provider invitation and sessions."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    async def request_fresh_link(self, email: str) -> None:
        """Ask the provider to deliver a link only for already-invited users."""
        if not self._is_configured():
            return
        payload = {
            "email": email,
            "callbackUrl": self._settings.callback_url,
        }
        await self._post_provider(
            self._settings.identity_provider_link_path,
            payload,
        )

    async def exchange_callback_proof(self, proof: str) -> CallbackExchange:
        """Exchange a provider single-use proof for a managed session."""
        if not self._is_configured():
            return CallbackExchange(status=CallbackStatus.TEMPORARY_FAILURE)
        try:
            data = await self._post_provider(
                self._settings.identity_provider_callback_path,
                {"proof": proof},
            )
        except IdentityVerificationError:
            return CallbackExchange(status=CallbackStatus.TEMPORARY_FAILURE)

        status_name = str(data.get("status", "invalid")).lower()
        if status_name == CallbackStatus.ESTABLISHED.value:
            session_id = _read_nonblank_string(data, "sessionId")
            account_id = _read_nonblank_string(data, "accountId")
            if session_id is None or account_id is None:
                return CallbackExchange(status=CallbackStatus.TEMPORARY_FAILURE)
            csrf_token = _read_nonblank_string(data, "csrfToken")
            return CallbackExchange(
                status=CallbackStatus.ESTABLISHED,
                account_id=account_id,
                session_id=session_id,
                csrf_token=csrf_token or secrets.token_urlsafe(32),
            )
        if status_name == CallbackStatus.EXPIRED.value:
            return CallbackExchange(status=CallbackStatus.EXPIRED)
        if status_name == CallbackStatus.USED.value:
            return CallbackExchange(status=CallbackStatus.USED)
        if status_name == CallbackStatus.TEMPORARY_FAILURE.value:
            return CallbackExchange(status=CallbackStatus.TEMPORARY_FAILURE)
        return CallbackExchange(status=CallbackStatus.INVALID)

    async def verify_session(self, session_id: str) -> VerifiedIdentity | None:
        """Ask the provider to verify an active session on every request."""
        if not self._is_configured():
            raise IdentityVerificationError
        data = await self._post_provider(
            self._settings.identity_provider_session_path,
            {"sessionId": session_id},
        )
        active = bool(data.get("active"))
        if not active:
            return None
        account_id = _read_nonblank_string(data, "accountId")
        if account_id is None:
            raise IdentityVerificationError
        return VerifiedIdentity(account_id=account_id)

    def account_is_disabled(self, account_id: str) -> bool:
        """Ask the provider for current disabled-account purge eligibility."""
        if not self._is_configured():
            raise IdentityVerificationError
        data = self._post_provider_sync(
            self._settings.identity_provider_account_status_path,
            {"accountId": account_id, "purpose": "purge-disabled-check"},
        )
        return bool(data.get("disabled"))

    def _is_configured(self) -> bool:
        return bool(
            self._settings.identity_provider_url
            and self._settings.identity_provider_api_key
        )

    async def _post_provider(
        self,
        path: str,
        payload: dict[str, str],
    ) -> dict[str, Any]:
        url = urljoin(f"{self._settings.identity_provider_url.rstrip('/')}/", path)
        headers = {
            "Authorization": f"Bearer {self._settings.identity_provider_api_key}",
            "Content-Type": "application/json",
        }
        csrf_token = secrets.token_urlsafe(32)
        headers["X-Request-Nonce"] = csrf_token
        timeout = self._settings.identity_provider_timeout_seconds
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(
                    url,
                    headers=headers,
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise IdentityVerificationError from exc
        if not isinstance(data, dict):
            raise IdentityVerificationError
        return data

    def _post_provider_sync(
        self,
        path: str,
        payload: dict[str, str],
    ) -> dict[str, Any]:
        url = urljoin(f"{self._settings.identity_provider_url.rstrip('/')}/", path)
        headers = {
            "Authorization": f"Bearer {self._settings.identity_provider_api_key}",
            "Content-Type": "application/json",
            "X-Request-Nonce": secrets.token_urlsafe(32),
        }
        timeout = self._settings.identity_provider_timeout_seconds
        try:
            with httpx.Client(timeout=timeout) as client:
                response = client.post(url, headers=headers, json=payload)
                response.raise_for_status()
                data = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise IdentityVerificationError from exc
        if not isinstance(data, dict):
            raise IdentityVerificationError
        return data


def _read_nonblank_string(data: dict[str, Any], key: str) -> str | None:
    value = data.get(key)
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None


def create_identity_provider(settings: Settings) -> ManagedIdentityProvider:
    """Create the configured provider adapter."""
    return ManagedIdentityProvider(settings)
