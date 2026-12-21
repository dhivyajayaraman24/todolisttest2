"""FastAPI application entrypoint."""

from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response
from pydantic import BaseModel

from .auth import router as auth_router
from .config import get_settings
from .identity_provider import create_identity_provider


class HealthResponse(BaseModel):
    """Readiness response without private data."""

    status: str


app = FastAPI(title="Private To-Do List API", docs_url=None, redoc_url=None)
app.state.identity_provider = create_identity_provider(get_settings())
app.include_router(auth_router)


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
