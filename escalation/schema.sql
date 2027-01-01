CREATE TABLE IF NOT EXISTS tickets (
    ticket_id    TEXT PRIMARY KEY,
    title        TEXT NOT NULL,
    status       TEXT NOT NULL CHECK (status IN ('Open', 'Closed')),
    created_at   TEXT NOT NULL,
    due_at       TEXT NOT NULL,
    escalated_at TEXT
);

-- One row per attempt, so a ticket that needed the fallback has two.
CREATE TABLE IF NOT EXISTS escalation_log (
    log_id    INTEGER PRIMARY KEY,
    ticket_id TEXT NOT NULL REFERENCES tickets (ticket_id),
    logged_at TEXT NOT NULL,
    method    TEXT NOT NULL CHECK (method IN ('API', 'UI')),
    succeeded INTEGER NOT NULL CHECK (succeeded IN (0, 1)),
    detail    TEXT NOT NULL
);
