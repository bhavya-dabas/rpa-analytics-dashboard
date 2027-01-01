"""Decides which tickets to escalate and how."""

import logging
from collections.abc import Callable

from .store import Store

log = logging.getLogger(__name__)

# An escalator takes a ticket and raises an exception if it could not escalate it.
Escalator = Callable[[dict], None]


def process_overdue(store: Store, via_api: Escalator, via_ui: Escalator) -> dict:
    """Escalate every overdue ticket, through the API or else through the UI.

    A ticket that fails both ways stays overdue, so the next run tries it again.
    """
    counts = {"escalated": 0, "failed": 0}
    for ticket in store.overdue_tickets():
        for method, escalate in (("API", via_api), ("UI", via_ui)):
            try:
                escalate(ticket)
            except Exception as error:  # any failure means: try the next way
                store.record_attempt(ticket["ticket_id"], method, False, str(error))
            else:
                store.record_attempt(ticket["ticket_id"], method, True, "Escalated")
                counts["escalated"] += 1
                break
        else:
            counts["failed"] += 1
            log.error("Could not escalate %s by any method", ticket["ticket_id"])
    return counts
