"""Reads and writes tickets in SQLite. Times are UTC, as 'YYYY-MM-DD HH:MM:SS'."""

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

SCHEMA = Path(__file__).with_name("schema.sql").read_text()

# Title, hours since it was opened, hours until it is due (negative: overdue), status.
SAMPLE_TICKETS = [
    ("VPN drops every few minutes", 30, -6, "Open"),
    ("Core switch high CPU", 9, -1, "Open"),
    ("Backup job failed on db-02", 26, -2, "Open"),
    ("Disk 90% full on web-01", 5, 3, "Open"),
    ("New starter needs an account", 2, 22, "Open"),
    ("Mail queue delayed", 12, 1, "Open"),
    ("Certificate expiring soon", 48, -24, "Closed"),
    ("Printer offline", 50, 10, "Closed"),
]


def now() -> datetime:
    return datetime.now(timezone.utc)


def to_text(moment: datetime) -> str:
    return moment.strftime("%Y-%m-%d %H:%M:%S")


class Store:
    def __init__(self, path: str | Path):
        self.path = str(path)
        with self._connect() as db:
            db.executescript(SCHEMA)

    @contextmanager
    def _connect(self):
        db = sqlite3.connect(self.path, timeout=30)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        try:
            with db:  # commits, or rolls back if there was an error
                yield db
        finally:
            db.close()

    def add_ticket(self, ticket_id, title, created_at, due_at, status="Open"):
        with self._connect() as db:
            db.execute(
                "INSERT INTO tickets (ticket_id, title, status, created_at, due_at)"
                " VALUES (?, ?, ?, ?, ?)",
                (ticket_id, title, status, to_text(created_at), to_text(due_at)),
            )

    def add_sample_tickets(self) -> int:
        """Fill an empty database. Does nothing if it already has tickets."""
        with self._connect() as db:
            if db.execute("SELECT 1 FROM tickets LIMIT 1").fetchone():
                return 0
        for number, (title, age, due_in, status) in enumerate(SAMPLE_TICKETS, 1):
            self.add_ticket(
                f"TICK-{number}",
                title,
                created_at=now() - timedelta(hours=age),
                due_at=now() + timedelta(hours=due_in),
                status=status,
            )
        return len(SAMPLE_TICKETS)

    def overdue_tickets(self) -> list[dict]:
        """Open tickets past their due time that nobody has escalated yet."""
        with self._connect() as db:
            rows = db.execute(
                "SELECT * FROM tickets WHERE status = 'Open'"
                " AND escalated_at IS NULL AND due_at < ? ORDER BY due_at",
                (to_text(now()),),
            )
            return [dict(row) for row in rows]

    def record_attempt(self, ticket_id, method, succeeded, detail):
        """Log an attempt and, if it worked, mark the ticket, in one transaction."""
        moment = to_text(now())
        with self._connect() as db:
            db.execute(
                "INSERT INTO escalation_log"
                " (ticket_id, logged_at, method, succeeded, detail)"
                " VALUES (?, ?, ?, ?, ?)",
                (ticket_id, moment, method, succeeded, detail),
            )
            if succeeded:
                db.execute(
                    "UPDATE tickets SET escalated_at = ? WHERE ticket_id = ?",
                    (moment, ticket_id),
                )

    def stats(self) -> dict:
        with self._connect() as db:
            row = db.execute(
                "SELECT"
                " COUNT(*) FILTER (WHERE status = 'Open') AS open,"
                " COUNT(*) FILTER (WHERE status = 'Open' AND due_at < :now) AS overdue,"
                " COUNT(*) FILTER (WHERE substr(escalated_at, 1, 10) = substr(:now, 1, 10))"
                "   AS escalated_today"
                " FROM tickets",
                {"now": to_text(now())},
            ).fetchone()
            return dict(row)

    def recent_log(self, limit=10) -> list[dict]:
        with self._connect() as db:
            rows = db.execute(
                "SELECT log.*, tickets.title FROM escalation_log AS log"
                " JOIN tickets USING (ticket_id) ORDER BY log_id DESC LIMIT ?",
                (limit,),
            )
            return [dict(row) for row in rows]
