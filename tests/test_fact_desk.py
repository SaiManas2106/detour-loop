import json
from pathlib import Path
import tempfile
import unittest

from fact_desk import FactDesk
from tools import fact_desk_run as test
from tools.shift_audit import RESULT


class DeskTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "book"
        self.data = test.prepare()
        self.fixture = json.loads(RESULT.read_bytes())["collect"]

    def desk(self):
        return FactDesk(self.path, mode="recorded", **self.data)

    def test_cold_restart(self):
        calls = []

        def fixture(q, pool, source):
            calls.append(q["id"])
            return self.fixture[q["id"].split(".")[0]]

        test.collect(self.path, self.data, "recorded", fixture)
        self.assertEqual(len(set(calls)), 12)
        self.assertEqual(test.resume(self.path, self.data, "recorded")["reused"], 12)

    def test_partial_is_not_complete(self):
        with self.desk() as d:
            first = d.review("N01")
            self.assertEqual(first["status"], "open")
            self.assertEqual(first["comparison"], {})
            with self.assertRaises(ValueError):
                d.cite("N01", ["orchard08"], first["whole"]["token"])
            d.cite("N01.1", ["orchard10"], first["facts"][0]["token"])
            self.assertEqual(d.review("N01")["status"], "partial")
            d.event("remove", "orchard10", 0, False)
            self.assertEqual(d.review("N01")["status"], "recheck")

    def test_edition_change_or_mixed_station(self):
        with self.desk():
            pass
        self.data["questions"]["N01.1"]["query"] += "?"
        with self.assertRaises(ValueError):
            self.desk()
        self.data["questions"]["N01.1"]["station"] = "larch"
        with self.assertRaisesRegex(ValueError, "sequence"):
            self.desk()

    def test_duplicate_winner_and_missing_source(self):
        with self.desk() as d:
            for k in ("N04", "N04.1", "N04.2"):
                d.retrieve(k, lambda *_: self.fixture["N04"])
            v = d.review("N04")
            self.assertEqual("open", v["status"])
            split = v["comparison"]["meaning"]["split"]
            self.assertEqual(1, len(split))
            d.event("remove", split[0], 0, False)
            self.assertNotIn(split[0], d.review("N04")["comparison"]["meaning"]["split"])
            self.assertEqual(d.pending(), {})
