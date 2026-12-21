"""Authenticated task API routes."""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .auth import get_request_identity, require_csrf
from .db import DatabaseConfigurationError, DatabaseOperationError
from .identity_provider import VerifiedIdentity
from .task_repository import (
    COMPLETED_STATUS,
    OPEN_STATUS,
    TaskRecord,
    TaskRepository,
)

router = APIRouter(prefix="/api/tasks", tags=["tasks"])

IdentityDependency = Annotated[VerifiedIdentity, Depends(get_request_identity)]
CsrfDependency = Annotated[None, Depends(require_csrf)]


class TaskResponse(BaseModel):
    """Task payload returned to the owning account."""

    id: str
    title: str
    status: Literal["open", "completed"]


class TaskCreate(BaseModel):
    """Create payload that rejects client ownership and status fields."""

    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=240)

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        """Require a trimmed nonblank title."""
        normalized = value.strip()
        if not normalized:
            msg = "Title must not be blank."
            raise ValueError(msg)
        return normalized


class TaskPatch(BaseModel):
    """Patch payload for explicit title and status updates."""

    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=240)
    status: Literal["open", "completed"] | None = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str | None) -> str | None:
        """Require a trimmed nonblank title when supplied."""
        if value is None:
            return value
        normalized = value.strip()
        if not normalized:
            msg = "Title must not be blank."
            raise ValueError(msg)
        return normalized

    @model_validator(mode="after")
    def validate_nonempty_patch(self) -> TaskPatch:
        """Require at least one mutable field."""
        if self.title is None and self.status is None:
            msg = "At least one field is required."
            raise ValueError(msg)
        return self


@router.get("", response_model=list[TaskResponse])
def list_tasks(identity: IdentityDependency) -> list[TaskResponse]:
    """Return tasks for the authenticated account only."""
    repository = _repository()
    try:
        return [_response(task) for task in repository.list_tasks(identity.account_id)]
    except DatabaseOperationError as exc:
        raise _temporary_store_error() from exc


@router.post(
    "",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_task(
    payload: TaskCreate,
    identity: IdentityDependency,
    _: CsrfDependency,
) -> TaskResponse:
    """Create an open task owned by the authenticated account."""
    repository = _repository()
    try:
        return _response(repository.create_task(identity.account_id, payload.title))
    except DatabaseOperationError as exc:
        raise _temporary_store_error() from exc


@router.patch("/{task_id}", response_model=TaskResponse)
def patch_task(
    task_id: str,
    payload: TaskPatch,
    identity: IdentityDependency,
    _: CsrfDependency,
) -> TaskResponse:
    """Set explicit task fields for a task owned by the account."""
    repository = _repository()
    try:
        task = repository.update_task(
            identity.account_id,
            task_id,
            title=payload.title,
            status=payload.status,
        )
    except DatabaseOperationError as exc:
        raise _temporary_store_error() from exc
    if task is None:
        raise _not_found()
    return _response(task)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: str,
    identity: IdentityDependency,
    _: CsrfDependency,
) -> Response:
    """Delete a task without revealing absent versus out-of-scope IDs."""
    repository = _repository()
    try:
        deleted = repository.delete_task(identity.account_id, task_id)
    except DatabaseOperationError as exc:
        raise _temporary_store_error() from exc
    if not deleted:
        raise _not_found()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _repository() -> TaskRepository:
    try:
        repository = TaskRepository()
        repository.migrate()
        return repository
    except DatabaseConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Task store is not configured.",
        ) from exc
    except DatabaseOperationError as exc:
        raise _temporary_store_error() from exc


def _response(task: TaskRecord) -> TaskResponse:
    status_value: Literal["open", "completed"]
    status_value = COMPLETED_STATUS if task.status == COMPLETED_STATUS else OPEN_STATUS
    return TaskResponse(id=task.id, title=task.title, status=status_value)


def _not_found() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Task was not found.",
    )


def _temporary_store_error() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Task store is temporarily unavailable.",
    )
