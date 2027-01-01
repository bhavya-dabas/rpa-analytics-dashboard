"""Command line: `escalation demo`, `escalation run` and `escalation dashboard`."""

import argparse
import logging
import time

from . import simulated
from .engine import process_overdue
from .store import Store
from .web import create_app


def main(argv=None):
    parser = argparse.ArgumentParser(prog="escalation", description=__doc__)
    parser.add_argument("--db", default="tickets.db", help="SQLite file to use")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("demo", help="add sample tickets and escalate once")
    run = commands.add_parser("run", help="escalate overdue tickets")
    run.add_argument("--every", type=int, metavar="SECONDS", help="repeat until stopped")
    dashboard = commands.add_parser("dashboard", help="show the dashboard")
    dashboard.add_argument("--port", type=int, default=5000)
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    store = Store(args.db)

    if args.command == "dashboard":
        create_app(store).run(port=args.port)
        return

    if args.command == "demo":
        print(f"Added {store.add_sample_tickets()} sample tickets.")
    while True:
        counts = process_overdue(store, simulated.via_api, simulated.via_ui)
        print(f"Escalated {counts['escalated']}, failed {counts['failed']}.")
        if not getattr(args, "every", None):
            break
        time.sleep(args.every)


if __name__ == "__main__":
    main()
