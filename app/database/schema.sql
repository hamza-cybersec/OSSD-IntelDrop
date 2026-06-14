-- IntelDrop relational schema
-- Owner: Hamiz Ahmed Khan (Database Architect & Backend Infrastructure Engineer)
--
-- Design notes:
--   * companies     -> one row per tracked SaaS product/pricing page
--   * snapshots     -> one row per captured version of a page (live or archived)
--   * changes       -> one row per AI-summarised diff between two snapshots
--   * audit_runs    -> log of every manual/scheduled scan that was triggered
--
-- Foreign keys are enabled at the connection level (see db.py). All timestamps
-- are stored as ISO-8601 UTC strings so they sort lexicographically.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS companies (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT    NOT NULL,
    url           TEXT    NOT NULL UNIQUE,
    category      TEXT    DEFAULT 'SaaS',
    is_active     INTEGER NOT NULL DEFAULT 1,        -- 1 = monitored, 0 = paused
    created_at    TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE TABLE IF NOT EXISTS snapshots (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id    INTEGER NOT NULL,
    source        TEXT    NOT NULL DEFAULT 'live',    -- 'live' | 'wayback'
    source_url    TEXT    NOT NULL,
    content       TEXT    NOT NULL,                   -- cleaned page text
    content_hash  TEXT    NOT NULL,                   -- sha256 of content
    word_count    INTEGER NOT NULL DEFAULT 0,
    captured_at   TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    FOREIGN KEY (company_id) REFERENCES companies (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS changes (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id      INTEGER NOT NULL,
    old_snapshot_id INTEGER,                          -- NULL for the very first snapshot
    new_snapshot_id INTEGER NOT NULL,
    summary         TEXT    NOT NULL,                 -- AI-generated summary
    severity        TEXT    NOT NULL DEFAULT 'info',  -- 'info' | 'minor' | 'major'
    has_changes     INTEGER NOT NULL DEFAULT 0,       -- 1 if a meaningful change was detected
    created_at      TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    FOREIGN KEY (company_id)      REFERENCES companies (id) ON DELETE CASCADE,
    FOREIGN KEY (old_snapshot_id) REFERENCES snapshots (id) ON DELETE SET NULL,
    FOREIGN KEY (new_snapshot_id) REFERENCES snapshots (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS audit_runs (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id    INTEGER,
    trigger       TEXT    NOT NULL DEFAULT 'manual',  -- 'manual' | 'scheduled'
    status        TEXT    NOT NULL DEFAULT 'pending',  -- 'pending' | 'success' | 'failed'
    message       TEXT,
    started_at    TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    finished_at   TEXT,
    FOREIGN KEY (company_id) REFERENCES companies (id) ON DELETE CASCADE
);

-- Indexes for the most common dashboard queries
CREATE INDEX IF NOT EXISTS idx_snapshots_company  ON snapshots (company_id, captured_at);
CREATE INDEX IF NOT EXISTS idx_changes_company    ON changes (company_id, created_at);
CREATE INDEX IF NOT EXISTS idx_audit_company       ON audit_runs (company_id, started_at);
