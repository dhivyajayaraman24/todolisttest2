"""FastAPI application entrypoint."""

from collections.abc import Awaitable, Callable
from typing import Annotated

from fastapi import Depends, FastAPI, Request, Response
from pydantic import BaseModel

from .auth import router as auth_router
from .config import Settings, get_settings
from .identity_provider import create_identity_provider
from .preview_auth import router as preview_router
from .tasks import router as tasks_router

SettingsDependency = Annotated[Settings, Depends(get_settings)]


class HealthResponse(BaseModel):
    """Readiness response without private data."""

    status: str


class CapabilityResponse(BaseModel):
    """Frontend-safe runtime capabilities without secrets or credentials."""

    localPreviewLogin: bool


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create the API app with preview routes only in local preview."""
    resolved_settings = settings or get_settings()
    application = FastAPI(
        title="Private To-Do List API",
        docs_url=None,
        redoc_url=None,
    )
    application.state.identity_provider = create_identity_provider(
        resolved_settings,
    )
    application.include_router(auth_router)
    application.include_router(preview_router)
    application.include_router(tasks_router)
    return application


app = create_app()


@app.middleware("http")
async def strip_callback_proof_from_scope(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    """Remove callback proof from downstream access-log request metadata."""
    if request.url.path == "/api/auth/callback":
        request.state.callback_proof = request.query_params.get("proof")
        request.scope["query_string"] = b""
    return await call_next(request)


@app.get("/api/health", response_model=HealthResponse, tags=["system"])
async def health() -> HealthResponse:
    """Report API readiness for BuildIQ."""
    return HealthResponse(status="ok")


@app.get(
    "/api/capabilities",
    response_model=CapabilityResponse,
    tags=["system"],
)
async def capabilities(settings: SettingsDependency) -> CapabilityResponse:
    """Return frontend-safe feature flags for the current runtime."""
    return CapabilityResponse(**settings.frontend_capabilities)
