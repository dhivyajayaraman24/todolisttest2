CREATE TABLE IF NOT EXISTS task (
    id TEXT PRIMARY KEY,
    owner_id TEXT NOT NULL,
    title TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('open', 'completed')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_task_owner_status ON task (owner_id, status);

CREATE TABLE IF NOT EXISTS purge_audit (
    id TEXT PRIMARY KEY,
    operator_id TEXT NOT NULL,
    target_account_id TEXT NOT NULL,
    outcome TEXT NOT NULL,
    occurred_at TEXT NOT NULL
);
