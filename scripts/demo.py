"""Four daily runs on fictional data:  python scripts/demo.py"""
import json
from datetime import datetime
from pathlib import Path

from sync import needs_action, run_sync

DATA = Path(__file__).resolve().parents[1] / "samples" / "shipment_history.json"
PAGE_SIZE = 1  # tiny pages, so the demo can fail partway through


def fake_api(history, now, fail=False):
    """Return a fetch_page function that behaves like the API did at the time 'now'."""
    def fetch_page(changed_after, token):
        latest = {}
        for s in sorted(history, key=lambda x: x["changed_at"]):
            if datetime.fromisoformat(s["changed_at"]) <= now:
                latest[s["id"]] = s
        found = [s for s in latest.values() if datetime.fromisoformat(s["changed_at"]) >= changed_after]
        start = token or 0
        if fail and start:
            raise ConnectionError("API timeout on page 2")
        end = start + PAGE_SIZE
        return found[start:end], end if end < len(found) else None
    return fetch_page


def show(rows):
    print(f"  {'Shipment':<9}{'Created':<12}{'Status':<11}{'Shipped':>8}{'Received':>9}{'Diff':>6}  Notes")
    for r in rows.values():
        print(f"  {r['shipment_id']:<9}{r['created'] or '(none)':<12}{r['status']:<11}{r['shipped']:>8}"
              f"{r['received']:>9}{r['discrepancy']:>6}  {r['notes']}")


def main():
    history, rows, checkpoint = json.loads(DATA.read_text()), {}, None
    for day, title in ((10, "first run, 90-day backfill"), (11, "daily run"),
                       (12, "API fails halfway"), (13, "next run catches up")):
        now = datetime(2030, 1, day, 6, 0)
        print(f"\n=== {now:%d %b %H:%M} | {title}")
        try:
            checkpoint, counts = run_sync(fake_api(history, now, fail=day == 12), rows, checkpoint, now)
            print("  " + ", ".join(f"{v} {k}" for k, v in counts.items()))
            show(rows)
        except ConnectionError as e:
            print(f"  Stopped: {e}. Nothing written, checkpoint stays at {checkpoint:%d %b %H:%M}")
        if day == 10:
            rows["SHP-001"]["notes"] = "Claim opened"
            print("  (a team member types 'Claim opened' on SHP-001)")
    print("\n=== Team follow-up list (discrepancy greater than 0)")
    for r in needs_action(rows):
        print(f"  {r['shipment_id']}: {r['discrepancy']} units missing  {r['notes']}")


if __name__ == "__main__":
    main()
