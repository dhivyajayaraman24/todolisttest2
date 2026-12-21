"""Non-public operator command to purge an eligible account's tasks."""

from __future__ import annotations

import argparse
import sys
import uuid

from .config import Settings
from .db import Database, DatabaseOperationError
from .identity_provider import (
    IdentityVerificationError,
    create_identity_provider,
)
from .task_repository import utc_now


def main(argv: list[str] | None = None) -> int:
    """Run the operator-only purge command."""
    parser = argparse.ArgumentParser(description="Purge eligible account tasks.")
    parser.add_argument("--operator", required=True)
    parser.add_argument("--target-account-id", required=True)
    parser.add_argument("--disabled-confirmed", action="store_true")
    parser.add_argument("--recovery-window-elapsed", action="store_true")
    parser.add_argument("--checklist-evidence", required=True)
    args = parser.parse_args(argv)
    settings = Settings()
    try:
        outcome = purge_account_tasks(
            settings=settings,
            operator_id=args.operator,
            target_account_id=args.target_account_id,
            disabled_confirmed=args.disabled_confirmed,
            recovery_window_elapsed=args.recovery_window_elapsed,
            checklist_evidence=args.checklist_evidence,
        )
    except DatabaseOperationError as exc:
        print(f"Purge failed: {exc}", file=sys.stderr)
        return 1
    print(outcome)
    return 0 if outcome == "purged" else 2


def purge_account_tasks(
    settings: Settings,
    operator_id: str,
    target_account_id: str,
    disabled_confirmed: bool,
    recovery_window_elapsed: bool,
    checklist_evidence: str,
) -> str:
    """Delete eligible target tasks and audit the content-free outcome."""
    operator = operator_id.strip().lower()
    target = target_account_id.strip()
    if not operator or operator not in settings.authorized_operators:
        return _audit_only(settings, operator or "unknown", target, "denied")
    if not target:
        return _audit_only(settings, operator, "unknown", "denied")
    if (
        not disabled_confirmed
        or not recovery_window_elapsed
        or not checklist_evidence.strip()
        or (
            not settings.local_preview
            and not _trusted_disabled_confirmation(settings, target)
        )
    ):
        return _audit_only(settings, operator, target, "ineligible")
    return _purge_and_audit(settings, operator, target)


def _trusted_disabled_confirmation(
    settings: Settings,
    target_account_id: str,
) -> bool:
    if settings.local_preview:
        return _local_preview_account_is_disabled(settings, target_account_id)
    provider = create_identity_provider(settings)
    try:
        return provider.account_is_disabled(target_account_id)
    except IdentityVerificationError:
        return False


def _local_preview_account_is_disabled(
    settings: Settings,
    target_account_id: str,
) -> bool:
    database = Database(settings)
    database.migrate_preview()
    sql = database.bind(
        """
        SELECT disabled_at
        FROM preview_account
        WHERE id = :target_account_id
        """,
    )
    with database.connect() as conn:
        row = conn.execute(
            sql,
            {"target_account_id": target_account_id},
        ).fetchone()
    return row is not None and bool(row["disabled_at"])


def _audit_only(
    settings: Settings,
    operator_id: str,
    target_account_id: str,
    outcome: str,
) -> str:
    database = Database(settings)
    database.migrate()
    now = utc_now()
    with database.connect() as conn:
        conn.execute(
            database.bind(
                """
                INSERT INTO purge_audit (
                    id, operator_id, target_account_id, outcome, occurred_at
                )
                VALUES (:id, :operator_id, :target_account_id, :outcome, :occurred_at)
                """,
            ),
            {
                "id": str(uuid.uuid4()),
                "operator_id": operator_id,
                "target_account_id": target_account_id,
                "outcome": outcome,
                "occurred_at": now,
            },
        )
        conn.commit()
    return outcome


def _purge_and_audit(
    settings: Settings,
    operator_id: str,
    target_account_id: str,
) -> str:
    database = Database(settings)
    database.migrate()
    now = utc_now()
    with database.connect() as conn:
        try:
            conn.execute(
                database.bind("DELETE FROM task WHERE owner_id = :owner_id"),
                {"owner_id": target_account_id},
            )
            conn.execute(
                database.bind(
                    """
                    INSERT INTO purge_audit (
                        id, operator_id, target_account_id, outcome, occurred_at
                    )
                    VALUES (
                        :id, :operator_id, :target_account_id,
                        :outcome, :occurred_at
                    )
                    """,
                ),
                {
                    "id": str(uuid.uuid4()),
                    "operator_id": operator_id,
                    "target_account_id": target_account_id,
                    "outcome": "purged",
                    "occurred_at": now,
                },
            )
            conn.commit()
        except Exception as exc:
            conn.rollback()
            raise DatabaseOperationError("Could not purge eligible tasks.") from exc
    return "purged"


if __name__ == "__main__":
    raise SystemExit(main())
