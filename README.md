# RPA Ticket Escalation and Analytics Dashboard

[![CI](https://github.com/bhavya-dabas/rpa-analytics-dashboard/actions/workflows/ci.yml/badge.svg)](https://github.com/bhavya-dabas/rpa-analytics-dashboard/actions/workflows/ci.yml)

Finds support tickets that have passed their due time, escalates them
automatically, and shows the results on a dashboard. Built with Python, Flask
and SQLite.

![Dashboard with ticket counts and the latest escalation attempts](docs/dashboard.png)

## How it works

```mermaid
flowchart LR
    db[(SQLite)] -->|overdue tickets| engine[Escalation engine]
    engine --> api{API works?}
    api -->|yes| record[Record the attempt]
    api -->|no| ui{UI automation works?}
    ui -->|yes| record
    ui -->|no| retry[Log the failure<br>and retry next run]
    record --> db
    retry --> db
    db --> dashboard[Flask dashboard]
```

1. The engine selects open tickets that are past their due time and have not
   been escalated.
2. It tries the ticketing system's API first. If that fails, it falls back to
   automating the web page.
3. Every attempt is logged. A ticket that fails both ways stays in the queue
   for the next run.

**The ticketing system is simulated.** The two functions in
[`simulated.py`](escalation/simulated.py) stand in for a real one, and one
sample ticket fails on purpose to show the fallback. Replace them to connect a
real system.

## Run it

You need Python 3.11 or later.

```bash
git clone https://github.com/bhavya-dabas/rpa-analytics-dashboard.git
cd rpa-analytics-dashboard
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

escalation demo
escalation dashboard
```

On Windows, activate with `.venv\Scripts\activate` instead. Open
<http://localhost:5000>, or add `--port 5001` if that port is taken, as it
often is on macOS.

| Command | What it does |
| --- | --- |
| `escalation demo` | Adds sample tickets to an empty database and escalates once |
| `escalation run` | Escalates overdue tickets once |
| `escalation run --every 120` | Does so every two minutes until stopped |
| `escalation dashboard` | Serves the dashboard, which refreshes every 30 seconds |
| `pytest` | Runs the tests |

## Project structure

| File | Contents |
| --- | --- |
| [`engine.py`](escalation/engine.py) | The escalation and fallback logic |
| [`store.py`](escalation/store.py) | All database access |
| [`schema.sql`](escalation/schema.sql) | The tables |
| [`web.py`](escalation/web.py) | The dashboard |
| [`cli.py`](escalation/cli.py) | The commands |

## Limits

- It has no connection to a real ticketing system yet.
- Run only one engine at a time. Two could escalate the same ticket twice.
- The dashboard has no login and uses Flask's development server, so keep it on
  your own machine.

## Licence

[MIT](LICENSE)
