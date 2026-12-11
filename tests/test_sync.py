import sys
import unittest
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from sync import BACKFILL, created_from_name, discrepancy, needs_action, run_sync, window_start  # noqa: E402

NOW = datetime(2030, 1, 10, 6, 0)


def ship(sid="S1", status="CLOSED", shipped=10, received=8, name="STA (01/05/2030 09:12)-WH1"):
    return {"id": sid, "name": name, "destination": "WH1", "status": status, "shipped": shipped, "received": received}


def pages(*batches):
    return lambda after, token: (batches[token or 0], (token or 0) + 1 if (token or 0) + 1 < len(batches) else None)


class SyncTests(unittest.TestCase):
    def test_first_run_goes_back_90_days(self):
        self.assertEqual(window_start(None, NOW), NOW - BACKFILL)

    def test_later_runs_overlap_the_last_run(self):
        self.assertLess(window_start(NOW, NOW + timedelta(days=1)), NOW)

    def test_discrepancy_is_blank_until_closed(self):
        self.assertEqual((discrepancy("RECEIVING", 10, 4), discrepancy("CLOSED", 10, 4)), ("", 6))

    def test_created_date_comes_from_the_name(self):
        self.assertEqual(created_from_name("STA (01/05/2030 09:12)-WH1"), "2030-01-05")

    def test_renamed_or_invalid_names_give_a_blank_date(self):
        self.assertEqual([created_from_name(n) for n in ("Spring restock", "STA (13/45/2030)", "", None)], [""] * 4)

    def test_reads_every_page(self):
        rows = {}
        run_sync(pages([ship("S1")], [ship("S2")], [ship("S3")]), rows, None, NOW)
        self.assertEqual(len(rows), 3)

    def test_same_shipment_twice_keeps_one_row(self):
        rows = {}
        run_sync(pages([ship()]), rows, None, NOW)
        _, counts = run_sync(pages([ship()]), rows, NOW, NOW + timedelta(days=1))
        self.assertEqual((len(rows), counts["unchanged"]), (1, 1))

    def test_update_keeps_what_people_typed(self):
        rows = {}
        run_sync(pages([ship(received=8)]), rows, None, NOW)
        rows["S1"]["notes"] = "Claim opened"
        run_sync(pages([ship(received=9)]), rows, NOW, NOW + timedelta(days=1))
        self.assertEqual((rows["S1"]["notes"], rows["S1"]["discrepancy"]), ("Claim opened", 1))

    def test_reopened_shipment_clears_the_discrepancy(self):
        rows = {}
        run_sync(pages([ship()]), rows, None, NOW)
        run_sync(pages([ship(status="RECEIVING")]), rows, NOW, NOW + timedelta(days=1))
        self.assertEqual((rows["S1"]["discrepancy"], needs_action(rows)), ("", []))

    def test_failure_on_a_later_page_writes_nothing(self):
        def broken(after, token):
            if token:
                raise ConnectionError
            return [ship()], 1
        rows = {}
        with self.assertRaises(ConnectionError):
            run_sync(broken, rows, NOW, NOW + timedelta(days=1))
        self.assertEqual(rows, {})

    def test_follow_up_list_has_only_missing_units_largest_first(self):
        rows = {}
        run_sync(pages([ship("OK", received=10), ship("EXTRA", received=12), ship("SMALL", received=9),
                        ship("BIG", received=2), ship("OPEN", "RECEIVING", received=0)]), rows, None, NOW)
        self.assertEqual([r["shipment_id"] for r in needs_action(rows)], ["BIG", "SMALL"])


if __name__ == "__main__":
    unittest.main()
