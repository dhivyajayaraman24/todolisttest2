"""Local BuildIQ preview login routes."""

from __future__ import annotations

import hashlib
import hmac
import secrets
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, Field, field_validator
from starlette.concurrency import run_in_threadpool

from .config import Settings, get_settings
from .db import DatabaseOperationError, get_database
from .identity_provider import VerifiedIdentity
from .task_repository import utc_now

router = APIRouter(prefix="/api/preview", tags=["preview"])

PBKDF2_ITERATIONS = 390_000


class PreviewLoginRequest(BaseModel):
    """Local preview credential login payload."""

    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=256)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        """Normalize email for case-insensitive lookup."""
        normalized = value.strip().lower()
        if not normalized:
            msg = "Email is required."
            raise ValueError(msg)
        return normalized


class PreviewLoginResponse(BaseModel):
    """Login result for the generated app."""

    ok: bool


class PreviewCredentialsResponse(BaseModel):
    """Credential values returned only to the external BuildIQ panel."""

    email: str
    password: str
    role: str


SettingsDependency = Annotated[Settings, Depends(get_settings)]


def hash_password(password: str) -> str:
    """Hash a password with a one-way application helper."""
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        PBKDF2_ITERATIONS,
    ).hex()
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Check a submitted password against a stored one-way hash."""
    try:
        algorithm, iterations_text, salt, expected = stored_hash.split("$", 3)
        iterations = int(iterations_text)
    except ValueError:
        return False
    if algorithm != "pbkdf2_sha256":
        return False
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        iterations,
    ).hex()
    return hmac.compare_digest(digest, expected)


@router.post("/login", response_model=PreviewLoginResponse)
def preview_login(
    payload: PreviewLoginRequest,
    response: Response,
    settings: SettingsDependency,
) -> PreviewLoginResponse:
    """Establish an isolated local preview session."""
    if not settings.local_preview:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    try:
        account = _load_account(payload.email)
    except DatabaseOperationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Sign-in is temporarily unavailable.",
        ) from exc
    if account is None or not verify_password(
        payload.password,
        str(account["password_hash"]),
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sign in failed.",
        )

    session_id = secrets.token_urlsafe(32)
    csrf_token = secrets.token_urlsafe(32)
    try:
        _create_session(session_id, str(account["id"]))
    except DatabaseOperationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Sign-in is temporarily unavailable.",
        ) from exc
    response.set_cookie(
        settings.auth_cookie_name,
        session_id,
        httponly=True,
        secure=False,
        samesite=settings.cookie_samesite,
        path="/",
    )
    response.set_cookie(
        settings.csrf_cookie_name,
        csrf_token,
        httponly=False,
        secure=False,
        samesite=settings.cookie_samesite,
        path="/",
    )
    return PreviewLoginResponse(ok=True)


@router.get(
    "/login-credentials",
    response_model=PreviewCredentialsResponse,
    include_in_schema=False,
)
def preview_login_credentials(
    response: Response,
    settings: SettingsDependency,
) -> PreviewCredentialsResponse:
    """Expose seed credentials only for the external BuildIQ panel."""
    if not settings.local_preview or not settings.show_login_credentials:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    response.headers["Cache-Control"] = "no-store"
    return PreviewCredentialsResponse(
        email=settings.seed_admin_email,
        password=settings.seed_admin_password,
        role=settings.seed_admin_role,
    )


async def get_preview_identity(
    request: Request,
    settings: Settings,
) -> VerifiedIdentity | None:
    """Return local preview identity for a valid preview session cookie."""
    if not settings.local_preview:
        return None
    session_id = request.cookies.get(settings.auth_cookie_name)
    if not session_id:
        return None
    account_id = await run_in_threadpool(_load_session_account_id, session_id)
    if account_id is None:
        return None
    return VerifiedIdentity(account_id=account_id)


def _load_account(email: str) -> dict[str, object] | None:
    database = get_database()
    database.migrate()
    database.migrate_preview()
    sql = database.bind(
        """
        SELECT id, password_hash
        FROM preview_account
        WHERE email = :email AND disabled_at IS NULL
        """,
    )
    with database.connect() as conn:
        row = conn.execute(sql, {"email": email}).fetchone()
    return dict(row) if row is not None else None


def _create_session(session_id: str, account_id: str) -> None:
    database = get_database()
    database.migrate_preview()
    sql = database.bind(
        """
        INSERT INTO preview_session (id, account_id, created_at)
        VALUES (:id, :account_id, :created_at)
        """,
    )
    with database.connect() as conn:
        conn.execute(
            sql,
            {
                "id": session_id,
                "account_id": account_id,
                "created_at": utc_now(),
            },
        )
        conn.commit()


def _load_session_account_id(session_id: str) -> str | None:
    database = get_database()
    database.migrate()
    database.migrate_preview()
    sql = database.bind(
        """
        SELECT preview_session.account_id
        FROM preview_session
        JOIN preview_account ON preview_account.id = preview_session.account_id
        WHERE preview_session.id = :session_id
          AND preview_account.disabled_at IS NULL
        """,
    )
    with database.connect() as conn:
        row = conn.execute(sql, {"session_id": session_id}).fetchone()
    if row is None:
        return None
    return str(row["account_id"])
