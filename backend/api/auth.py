"""Authentication routes and dependencies."""

from __future__ import annotations

import hashlib
import re
import time
from dataclasses import dataclass
from typing import Annotated
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field, field_validator

from .config import Settings, get_settings
from .identity_provider import (
    CallbackStatus,
    IdentityVerificationError,
    ManagedIdentityProvider,
    VerifiedIdentity,
)
from .preview_auth import get_preview_identity

router = APIRouter(prefix="/api/auth", tags=["auth"])

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
SAFE_CALLBACK_REASONS = {
    CallbackStatus.EXPIRED: "expired",
    CallbackStatus.USED: "fresh_link_required",
    CallbackStatus.INVALID: "fresh_link_required",
    CallbackStatus.TEMPORARY_FAILURE: "temporary",
}


class LinkRequest(BaseModel):
    """Fresh-link request payload."""

    email: str = Field(min_length=3, max_length=254)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        """Validate basic email syntax without leaking invitation status."""
        normalized = value.strip().lower()
        if not EMAIL_PATTERN.fullmatch(normalized):
            msg = "Enter a valid email address."
            raise ValueError(msg)
        return normalized


class LinkAcknowledgement(BaseModel):
    """Generic acknowledgement for all syntactically valid requests."""

    ok: bool
    message: str


@dataclass
class _RateBucket:
    reset_at: float
    count: int = 0


_rate_buckets: dict[str, _RateBucket] = {}


def get_provider(request: Request) -> ManagedIdentityProvider:
    """Return the application-scoped identity provider adapter."""
    return request.app.state.identity_provider


ProviderDependency = Annotated[ManagedIdentityProvider, Depends(get_provider)]
SettingsDependency = Annotated[Settings, Depends(get_settings)]


def _rate_key(request: Request, email: str) -> str:
    client_host = request.client.host if request.client else "unknown"
    digest = hashlib.sha256(f"{client_host}:{email}".encode()).hexdigest()
    return digest


def _is_rate_limited(request: Request, email: str, settings: Settings) -> bool:
    now = time.time()
    key = _rate_key(request, email)
    bucket = _rate_buckets.get(key)
    if bucket is None or bucket.reset_at <= now:
        _rate_buckets[key] = _RateBucket(
            reset_at=now + settings.link_request_window_seconds,
            count=1,
        )
        return False
    bucket.count += 1
    return bucket.count > settings.link_request_limit


def _safe_redirect_url(settings: Settings, reason: str | None = None) -> str:
    if reason is None:
        return settings.app_base_url
    return f"{settings.app_base_url}?{urlencode({'signin': reason})}"


@router.post(
    "/link",
    response_model=LinkAcknowledgement,
    summary="Request a fresh sign-in link",
)
async def request_link(
    payload: LinkRequest,
    request: Request,
    provider: ProviderDependency,
    settings: SettingsDependency,
) -> LinkAcknowledgement:
    """Return the same acknowledgement for invited and uninvited users."""
    if not _is_rate_limited(request, payload.email, settings):
        try:
            await provider.request_fresh_link(payload.email)
        except IdentityVerificationError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Sign-in delivery is temporarily unavailable.",
            ) from exc
    return LinkAcknowledgement(
        ok=True,
        message="If this address can sign in, a fresh link will arrive shortly.",
    )


@router.get("/callback", include_in_schema=False)
async def auth_callback(
    request: Request,
    provider: ProviderDependency,
    settings: SettingsDependency,
) -> RedirectResponse:
    """Exchange provider proof server-side and redirect without raw details."""
    proof = getattr(request.state, "callback_proof", None)
    if not proof:
        return RedirectResponse(
            _safe_redirect_url(settings, "fresh_link_required"),
            status_code=status.HTTP_303_SEE_OTHER,
        )

    exchange = await provider.exchange_callback_proof(proof)
    if exchange.status is not CallbackStatus.ESTABLISHED:
        reason = SAFE_CALLBACK_REASONS.get(exchange.status, "fresh_link_required")
        return RedirectResponse(
            _safe_redirect_url(settings, reason),
            status_code=status.HTTP_303_SEE_OTHER,
        )

    response = RedirectResponse(
        _safe_redirect_url(settings),
        status_code=status.HTTP_303_SEE_OTHER,
    )
    response.set_cookie(
        settings.auth_cookie_name,
        exchange.session_id or "",
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        path="/",
    )
    response.set_cookie(
        settings.csrf_cookie_name,
        exchange.csrf_token or "",
        httponly=False,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        path="/",
    )
    return response


async def get_request_identity(
    request: Request,
    provider: ProviderDependency,
    settings: SettingsDependency,
) -> VerifiedIdentity:
    """Return a stable provider account ID after a live active-session check."""
    preview_identity = await get_preview_identity(request, settings)
    if preview_identity is not None:
        return preview_identity

    session_id = request.cookies.get(settings.auth_cookie_name)
    if not session_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sign in is required.",
        )
    try:
        identity = await provider.verify_session(session_id)
    except IdentityVerificationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Identity verification is temporarily unavailable.",
        ) from exc
    if identity is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sign in is required.",
        )
    return identity


async def require_csrf(
    request: Request,
    response: Response,
    settings: SettingsDependency,
) -> None:
    """Protect cookie-authenticated writes with a double-submit CSRF token."""
    del response
    cookie_token = request.cookies.get(settings.csrf_cookie_name)
    header_token = request.headers.get("x-csrf-token")
    if not cookie_token or not header_token or cookie_token != header_token:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Request could not be verified.",
        )
