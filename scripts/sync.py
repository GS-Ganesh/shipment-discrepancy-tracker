"""Reference version of the shipment sync. Standard library only, no network.

The live workflow is a Make.com scenario. This file shows the same rules in code
so they can be read, run and tested.
"""
import re
from datetime import datetime, timedelta

BACKFILL = timedelta(days=90)
OVERLAP = timedelta(minutes=10)
CLOSED = "CLOSED"
API_COLUMNS = ("name", "destination", "status", "shipped", "received")
MANUAL_COLUMNS = ("owner", "notes")

_NAME_DATE = re.compile(r"\((\d{2})/(\d{2})/(\d{4})\b")


def created_from_name(name: str) -> str:
    """Read the date from a name like 'STA (01/05/2030 09:12)-WH1' (month first).

    Returns '' when the name has no valid date, for example after a rename.
    """
    m = _NAME_DATE.search(name or "")
    if not m:
        return ""
    month, day, year = map(int, m.groups())
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return ""


def discrepancy(status: str, shipped: int, received: int):
    """Shipped minus received, for closed shipments only. '' while still open."""
    return shipped - received if status == CLOSED else ""


def window_start(checkpoint, now: datetime) -> datetime:
    """First run goes back 90 days. Later runs start just before the last good run."""
    return now - BACKFILL if checkpoint is None else checkpoint - OVERLAP


def upsert(rows: dict, shipment: dict, now: datetime) -> str:
    """Add or update one row by shipment ID. Columns typed by people are never touched."""
    sid = shipment["id"]
    row = rows.get(sid)
    result = "updated" if row else "added"
    if row is None:
        row = rows[sid] = {"shipment_id": sid, **{c: "" for c in MANUAL_COLUMNS}}
    elif all(row[c] == shipment[c] for c in API_COLUMNS):
        result = "unchanged"
    row.update({c: shipment[c] for c in API_COLUMNS})
    row["created"] = created_from_name(shipment["name"])
    row["discrepancy"] = discrepancy(shipment["status"], shipment["shipped"], shipment["received"])
    row["last_synced"] = now.isoformat(timespec="minutes")
    return result


def run_sync(fetch_page, rows: dict, checkpoint, now: datetime):
    """One scheduled run. Returns (new checkpoint, counts).

    fetch_page(changed_after, token) returns (shipments, next_token).
    All pages are read before any row is written. If a page fails, the error is
    raised, nothing is half-written, and the old checkpoint stays in place.
    """
    changed_after, token, shipments = window_start(checkpoint, now), None, []
    while True:
        page, token = fetch_page(changed_after, token)
        shipments.extend(page)
        if not token:
            break
    counts = {"added": 0, "updated": 0, "unchanged": 0}
    for shipment in shipments:
        counts[upsert(rows, shipment, now)] += 1
    return now, counts


def needs_action(rows: dict) -> list:
    """Closed shipments where fewer units arrived than were sent, largest gap first."""
    short = [r for r in rows.values() if r["discrepancy"] != "" and r["discrepancy"] > 0]
    return sorted(short, key=lambda r: r["discrepancy"], reverse=True)
