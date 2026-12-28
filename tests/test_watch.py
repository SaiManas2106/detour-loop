"""The offline editor watch uses no accounts or network."""
from importlib.util import find_spec
import json
from pathlib import Path
import tempfile
import unittest

from tools.watch import load, review, track, OPEN_LIMIT


AT = 1_780_000_000
SCOPE = {"lift": "400"}


def row(lift, text="", station="Central", **updates):
    item = dict(id=f"a{lift}", lift=str(lift), modified=AT-90, start=AT-120,
                end=AT+600, header=f"{station} Elevator {lift} unavailable", text=text)
    item.update(updates)
    return item


class WatchTests(unittest.TestCase):
    def test_incoming_cross_station_and_unrelated_pair(self):
        rows = [row(400), row(401, "To exit: take Elevator 400.", station="West"),
                row(500, "Take Lift 501.", station="East"), row(501, "Take Lift 500.", station="East")]
        for scope in (SCOPE, {"station": "central"}):
            result = review(rows, AT, scope)
            self.assertEqual(result["status"], "conflict")
            self.assertEqual([x["id"] for x in result["notices"]], ["a400", "a401"])
            self.assertEqual(result["matched_ids"], ["a400"])
            self.assertEqual(result["conflicts"][0]["use"], "exit")

    def test_station_name_is_literal(self):
        rows = [row(400, "Use lift 402.", station="South Station")]
        self.assertEqual(review(rows, AT, {"station": "South Station"})["matched_ids"], ["a400"])
        self.assertEqual(review(rows, AT, {"station": ".*"})["status"], "unknown")

    def test_other_option_stays_unverified(self):
        result = review([row(400, "Use elevators 401 or 402."), row(401, "Use lift 400.")], AT, SCOPE)
        self.assertEqual(result["status"], "loop")
        self.assertEqual(result["unverified"], ["402"])

    def test_open_lead_is_not_a_bounded_conflict(self):
        result = review([row(400, "Take lift 401."), row(401, end=None)], AT, SCOPE)
        self.assertEqual(result["status"], "possible")
        self.assertFalse(result["conflicts"])
        self.assertEqual(result["possible"][0]["target"], "a401")

    def test_expired_and_stale_records_are_quarantined(self):
        old = row(400, "Take elevator 401.", start=AT-95000, modified=AT-OPEN_LIMIT, end=None)
        result = review([old, row(401), row(400, id="other", end=AT)], AT, SCOPE)
        self.assertEqual(result["status"], "unknown")
        self.assertFalse(result["possible"] or result["conflicts"])
        self.assertEqual({n["disposition"] for n in result["notices"]}, {"elapsed", "stale_open"})
        self.assertEqual([x["check_notice"] for x in result["needs_refresh"]],["a400"])

    def test_no_refresh_for_two_old_sources_or_already_covered_link(self):
        old=dict(start=AT-90000,modified=AT-90000,end=None)
        a=row(400,"Take lift 401.",**old)
        b=row(401,"Take lift 400.",**old)
        self.assertEqual(review([a,b],AT,SCOPE)["needs_refresh"],[])
        fresh=row(400,"Take lift 401.",id="new")
        self.assertEqual(review([a,fresh,row(401)],AT,SCOPE)["needs_refresh"],[])
        self.assertFalse(review([a,row(401,closed=AT)],AT,SCOPE)["needs_refresh"])

    def test_ambiguous_revision_and_mismatched_identity(self):
        target = row(401, "Use elevator 400.")
        for rows, reason in (([row(400), row(400, start=AT)], "ambiguous_revision"),
                             ([row(400, header="North Elevator 405")], "identity_uncertain")):
            result = review([target, *rows], AT, SCOPE)
            self.assertEqual(result["status"], "unknown")
            self.assertEqual(result["notices"][0]["disposition"], reason)
            self.assertFalse(result["possible"] or result["conflicts"])

    def test_gap_never_shows_a_later_repair(self):
        result = review([row(400, end=AT), row(400, "Shuttle update", modified=AT+1)], AT, SCOPE)
        self.assertEqual(result["status"], "unknown")
        self.assertNotIn("Shuttle", json.dumps(result))

    def test_change_tracking_handles_aging_and_return_visits(self):
        rows = [row(400, "Use elevator 401."), row(401)]
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "state.json"
            initial = track(review(rows, AT, SCOPE), path)
            self.assertTrue(initial["first"])
            self.assertEqual(initial["added"], ["a400", "a401"])
            self.assertFalse(track(review(rows, AT+1, SCOPE), path)["changed"])
            expired = track(review(rows, AT+600, SCOPE), path)
            self.assertEqual(expired["revised"], ["a400"])
            self.assertEqual(expired["left_review"], ["a401"])
            self.assertNotIn("Use elevator", path.read_text(encoding="utf-8"))
            with self.assertRaises(ValueError):
                track(review(rows, AT, SCOPE), path)
            with self.assertRaises(ValueError):
                track(review(rows, AT+610, {"lift": "500"}), path)

    def test_unrelated_state_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "unrelated.json"
            path.write_text("{}", encoding="utf-8")
            with self.assertRaises(ValueError):
                track(review([], AT, SCOPE), path)
            self.assertEqual(path.read_text(encoding="utf-8"), "{}")

    @unittest.skipUnless(find_spec("duckdb"), "Archive adapter integration requires optional DuckDB")
    def test_parquet_temporal_selection(self):
        import duckdb

        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "sample.parquet"
            with duckdb.connect(":memory:") as db:
                db.execute("""
                    CREATE TABLE inputs AS SELECT id, 100 AS created_timestamp,
                        stamp AS last_modified_timestamp, withdrawal AS closed_timestamp,
                        kind AS effect_detail, facility AS "informed_entity.facility_id",
                        100 AS "active_period.start_timestamp", 900 AS "active_period.end_timestamp",
                        'Park Elevator ' || facility AS "header_text.translation.text",
                        body AS "description_text.translation.text", 'ESTIMATED' AS duration_certainty
                    FROM (VALUES
                        (1, 100, NULL, 'ELEVATOR_CLOSURE', '400', 'Use Elevator 401.'),
                        (1, 100, NULL, 'ELEVATOR_CLOSURE', '400', 'Use Elevator 401.'),
                        (1, 300, 300, 'ELEVATOR_CLOSURE', '400', 'Withdrawn.'),
                        (2, 110, NULL, 'ELEVATOR_CLOSURE', '401', 'Use Elevator 400.'),
                        (2, 310, NULL, 'ACCESS_ISSUE', '401', 'Changed type.')
                    ) v(id, stamp, withdrawal, kind, facility, body)
                """)
                db.table("inputs").write_parquet(str(path))
            rows = load(path, 200)
            self.assertEqual(len(rows), 2)
            result = review(rows, 200, SCOPE)
            self.assertEqual(result["status"], "loop")
            self.assertNotIn("Withdrawn", json.dumps(result))
            self.assertEqual([item["id"] for item in load(path, 300)], ["2"])
            self.assertEqual(load(path, 310), [])


if __name__ == "__main__":
    unittest.main()
