# Shipment Discrepancy Tracker

[![tests](https://github.com/GS-Ganesh/shipment-discrepancy-tracker/actions/workflows/tests.yml/badge.svg)](https://github.com/GS-Ganesh/shipment-discrepancy-tracker/actions/workflows/tests.yml)

Scheduled workflow that syncs inbound shipment data into a Google Sheet and flags quantity discrepancies for follow-up.

> **What is in this repo:** a sanitized reference version of a client workflow. The live version is a Make.com scenario. The Python code was written for this repo to show and test the same rules on fictional data.

## The problem

- The logistics team checked inbound shipment status by hand every day.
- Differences between units shipped and units received were easy to miss.
- There was no single live view of all shipments.

## The solution

A Make.com scenario runs once a day, before the team's morning shift. It pulls only the shipments that changed since the last run and keeps one Google Sheet up to date. The team looks only at rows where the discrepancy is greater than 0.

```mermaid
flowchart TD
    T[Daily schedule] --> F[Fetch shipments changed since the last run]
    F --> Q{Already in the sheet?}
    Q -- no --> A[Add a new row]
    Q -- yes --> U[Update that row]
    A --> C{Shipment closed?}
    U --> C
    C -- no --> B[Discrepancy stays blank]
    C -- yes --> D[Discrepancy = shipped - received]
    D --> E{Greater than 0?}
    E -- yes --> H[Team follows up]
    E -- no --> OK[Nothing to do]
```

## Key features

- 90-day backfill on the first run, then a daily sync of changes only
- Discrepancy calculated for closed shipments only, so shipments still being received raise no false alarms
- Created date read from the shipment name, because the API does not return it
- "Last synced" column on every row
- Columns colour-coded by who fills them: people, the API or the automation
- Notes typed by the team are never overwritten

## Try it

Python 3.9 or newer. No installs, keys or network access.

```bash
python scripts/demo.py
python -m unittest discover -s tests -v
```

The demo plays four days, including one where the API fails halfway:

```
=== 12 Jan 06:00 | API fails halfway
  Stopped: API timeout on page 2. Nothing written, checkpoint stays at 11 Jan 06:00

=== Team follow-up list (discrepancy greater than 0)
  SHP-001: 8 units missing  Claim opened
  SHP-002: 5 units missing
```

## Design decisions

| Decision | Why |
|---|---|
| Update rows by shipment ID | Re-running never creates duplicates |
| Move the checkpoint only after a successful run | A failed run is picked up in full the next day |
| Start each sync 10 minutes before the last one | Changes made while a sync was running are not missed |
| Use the run's start time as the checkpoint | Same reason: nothing falls in the gap |
| Leave a blank date when the name cannot be read | A blank is easy to spot, a wrong date is not |

## Known limitations

- The API returns no created or last-updated date. The created date depends on the shipment keeping its default name.
- In the original sheet, three columns needed a manual drag-down for new rows. [docs/sheet-setup.md](docs/sheet-setup.md) suggests formulas that avoid it.
- Running more often gives fresher data but uses more Make.com credits.

## Tech stack

Make.com, a shipment REST API, Google Sheets (with `IMPORTRANGE` lookups), and Python for the reference version.

## Repo layout

```
make-scenario/  how the Make.com scenario is built
docs/           sheet columns, colours and formulas
scripts/        sync rules and demo
samples/        fictional shipment history
tests/          unit tests
```
