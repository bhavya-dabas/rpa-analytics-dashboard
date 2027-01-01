from datetime import timedelta

import pytest

from escalation.cli import main
from escalation.engine import process_overdue
from escalation.store import Store, now
from escalation.web import create_app


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "tickets.db")


def add(store, ticket_id, due_in_hours, status="Open"):
    store.add_ticket(
        ticket_id,
        f"Title of {ticket_id}",
        created_at=now() - timedelta(days=3),
        due_at=now() + timedelta(hours=due_in_hours),
        status=status,
    )


def works(ticket):
    pass


def fails(ticket):
    raise ConnectionError("down")


def attempts(store):
    return [(r["ticket_id"], r["method"], r["succeeded"]) for r in reversed(store.recent_log())]


def test_escalates_only_open_overdue_tickets_and_only_once(store):
    add(store, "overdue", -1)
    add(store, "not-due", 1)
    add(store, "closed", -1, status="Closed")

    assert process_overdue(store, works, fails) == {"escalated": 1, "failed": 0}
    assert process_overdue(store, works, fails) == {"escalated": 0, "failed": 0}
    assert attempts(store) == [("overdue", "API", 1)]
    assert store.stats() == {"open": 2, "overdue": 1, "escalated_today": 1}


def test_uses_the_ui_when_the_api_fails(store):
    add(store, "t", -1)
    assert process_overdue(store, fails, works) == {"escalated": 1, "failed": 0}
    assert attempts(store) == [("t", "API", 0), ("t", "UI", 1)]


def test_a_ticket_that_fails_both_ways_is_tried_again_next_time(store):
    add(store, "bad", -2)
    add(store, "good", -1)

    def fails_for_bad(ticket):
        if ticket["ticket_id"] == "bad":
            fails(ticket)

    assert process_overdue(store, fails_for_bad, fails) == {"escalated": 1, "failed": 1}
    assert [t["ticket_id"] for t in store.overdue_tickets()] == ["bad"]


def test_dashboard_shows_counts_and_escapes_titles(store):
    store.add_ticket("x", "<script>alert(1)</script>", now(), now() - timedelta(hours=1))
    process_overdue(store, works, works)
    page = create_app(store).test_client().get("/").text
    assert "<strong>1</strong>Open tickets" in page
    assert "<script>alert" not in page


def test_demo_can_be_repeated(tmp_path, capsys):
    db = str(tmp_path / "demo.db")
    main(["--db", db, "demo"])
    main(["--db", db, "demo"])
    assert capsys.readouterr().out.splitlines() == [
        "Added 8 sample tickets.",
        "Escalated 3, failed 0.",
        "Added 0 sample tickets.",
        "Escalated 0, failed 0.",
    ]
