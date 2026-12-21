"""Runtime configuration for backend-only secrets and provider settings."""

from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment-backed application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_base_url: str = "http://localhost:5173"
    callback_url: str = "http://localhost:8000/api/auth/callback"
    identity_provider_url: str = ""
    identity_provider_api_key: str = ""
    identity_provider_timeout_seconds: float = Field(default=3.0, gt=0)
    identity_provider_link_path: str = "/invitations/fresh-link"
    identity_provider_callback_path: str = "/callbacks/exchange"
    identity_provider_session_path: str = "/sessions/verify"
    identity_provider_account_status_path: str = "/accounts/status"
    invited_user_emails: str = ""
    auth_cookie_name: str = "managed_session"
    csrf_cookie_name: str = "csrf_token"
    cookie_secure: bool = True
    cookie_samesite: str = "lax"
    link_request_limit: int = Field(default=3, ge=1)
    link_request_window_seconds: int = Field(default=300, ge=1)
    database_url: str = ""
    local_preview: bool = False
    preview_sqlite_path: str = "var/local-preview.sqlite3"
    show_login_credentials: bool = False
    seed_admin_email: str = ""
    seed_admin_password: str = ""
    seed_admin_role: str = "owner"
    seed_initial_login: bool = False
    seed_admin_force_reset: bool = False
    authorized_purge_operators: str = ""

    @field_validator("cookie_samesite")
    @classmethod
    def validate_cookie_samesite(cls, value: str) -> str:
        """Restrict SameSite to browser-supported cookie policy values."""
        normalized = value.lower()
        if normalized not in {"lax", "strict", "none"}:
            msg = "cookie_samesite must be lax, strict or none"
            raise ValueError(msg)
        return normalized

    @property
    def invited_emails(self) -> set[str]:
        """Return normalized invited email addresses configured out of band."""
        return {
            email.strip().lower()
            for email in self.invited_user_emails.split(",")
            if email.strip()
        }

    @property
    def authorized_operators(self) -> set[str]:
        """Return normalized operator identifiers allowed to purge tasks."""
        return {
            operator.strip().lower()
            for operator in self.authorized_purge_operators.split(",")
            if operator.strip()
        }

    @property
    def frontend_capabilities(self) -> dict[str, bool]:
        """Return client-safe runtime capability flags."""
        return {"localPreviewLogin": self.local_preview}


@lru_cache
def get_settings() -> Settings:
    """Return cached runtime settings."""
    return Settings()
