import unittest

import archive_check
import desk
import notice_demo


class ArchiveCheckTest(unittest.TestCase):
    def setUp(self):
        self.labels = desk.read("context-transfer.json")
        self.predictions = desk.read("context-transfer-scores.json")["rows"]
        self.result = archive_check.example(self.labels, self.predictions)
        self.records = self.result["notices"]

    def reason(self, day=archive_check.DAY):
        return archive_check.compare(self.records, day)["pairs"][0]["reason"]

    def test_exact_pairs_in_archive(self):
        self.assertEqual([(p["source"], p["target"], p["reason"]) for p in self.result["pairs"]], [
            ("new21-02", "new21-01", "conflicts"),
            ("new21-02", "new21-03", "station"),
            ("new21-02", "new21-04", "station"),
            ("new21-04", "new21-02", "station")])

    def test_half_open_boundaries(self):
        for day in ("2026-05-10", "2026-07-04"):
            self.assertEqual(self.reason(day), "unconfirmed")
        for day in ("2026-05-11", "2026-07-03"):
            self.assertEqual(self.reason(day), "conflicts")

    def test_unknown_is_not_a_confirmed_overlap(self):
        self.records[0]["end"] = None
        self.assertEqual(self.reason(), "possible")
        self.records[0]["start"] = None
        self.assertEqual(self.reason(), "unconfirmed")

    def test_operator_namespace(self):
        self.records[0]["agency"] = "Another operator"
        self.assertEqual(self.reason(), "agency")

    def test_missing_station_cannot_match(self):
        self.records[0]["station"] = ""
        with self.assertRaises(ValueError):
            self.reason()

    def test_predictions_drive_replay(self):
        for row in self.labels:
            row["expected"] = ["999"]
        self.assertEqual(archive_check.example(self.labels, self.predictions), self.result)
        for row in self.predictions:
            row["context"] = []
        self.assertEqual(archive_check.example(self.labels, self.predictions)["pairs"], [])

    def test_description_is_not_a_lift_number(self):
        text = "🚇 Lift 42 is closed. Use the other lift near platform 1."
        result = notice_demo.inspect(text)
        self.assertEqual(result["suggested"], [])
        self.assertEqual(result["conflicts"], [])
        mark, = result["marks"]
        self.assertEqual(mark["role"], "location")
        self.assertEqual(text[slice(*mark["span"])], "platform 1")
        point, = result["access_points"]
        self.assertEqual(point["place"], mark["span"])
        self.assertEqual(text[slice(*point["span"])], "Use the other lift near platform 1")
