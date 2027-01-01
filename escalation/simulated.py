"""Stand-ins for a real ticketing system, so that the project runs on its own.

Replace these two functions to connect one. The first would call its REST API.
The second would drive its web page, for example with Playwright.
"""


def via_api(ticket: dict) -> None:
    # Backup tickets fail here to show the fallback at work.
    if "backup" in ticket["title"].lower():
        raise ConnectionError("Simulated API outage")


def via_ui(ticket: dict) -> None:
    pass
