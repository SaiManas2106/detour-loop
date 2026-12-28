import copy
import unittest
import sqlite3
from unittest.mock import patch
from contextlib import closing

import desk
from review_value import additional
from tools import impact, replay


class ReviewValueTests(unittest.TestCase):
    def setUp(self):
        self.series = replay.observations(desk.read("sprite-trace.json"))
        self.state = self.series["maverick"][1]
        self.drafts = self.state["drafts"]

    def test_only_supplements_when_both_slots_duplicate_stronger_evidence(self):
        original = copy.deepcopy(self.state)
        self.assertEqual(additional(self.state, self.drafts)[0]["id"], "m05")
        self.assertEqual(self.state, original)
        self.drafts[0]["basis"] = None
        self.assertEqual(additional(self.state, self.drafts), [])

    def test_incomplete_or_duplicate_ranking(self):
        self.assertEqual(additional(self.state, []), [])
        self.assertEqual(additional(self.state, self.drafts + self.drafts), [])
        self.drafts[0]["retrieval"] = None
        self.assertEqual(additional(self.state, self.drafts), [])

    def test_no_cross_time_leaks(self):
        for station, steps in self.series.items():
            for i, state in enumerate(steps):
                if i != 1 or station not in ("maverick", "assembly"):
                    self.assertFalse(additional(state, state["drafts"]))

    def test_different_lift_is_never_an_unnumbered_lead(self):
        line = next(d for d in self.drafts if d["id"] == "m05")
        for text in ("Use lift 14.", "Do not use elevator 63.", "Keep the platform clear."):
            line["text"] = text
            self.assertFalse(additional(self.state, self.drafts), text)
        line["text"] = "At platform 2, the courtyard lift is beside the kiosk."
        self.assertEqual(additional(self.state, self.drafts)[0]["rank"], 3)

    def test_private_acknowledgment_is_bound_to_supplement(self):
        hits = [x["retrieval"] for x in self.drafts if x["retrieval"]]
        hits.sort(key=lambda hit: hit["position"])
        with closing(sqlite3.connect(":memory:")) as db, patch("desk.search", return_value=(hits, "cached")):
            db.executescript(desk.SCHEMA)
            args = db, "maverick", self.state["at"]
            with patch("desk.additional", return_value=[]):
                previous = desk.review(*args)
            db.execute("INSERT INTO decisions VALUES(?,?,1)", ("maverick", previous["version"]))
            now = desk.review(*args)
            self.assertFalse(now["checked"])
            self.assertEqual(now["drafts"], previous["drafts"])
            self.assertEqual(now["additional_review"][0]["id"], "m05")
            self.assertNotEqual(now["version"], previous["version"])

    def test_recorded_digest_and_original_annotation_are_preserved(self):
        self.assertEqual(self.state["additional_review"][0]["rank"], 3)
        trace = desk.read("sprite-trace.json")
        past = next(r for r in trace if r["station"] == "maverick" and r["at"] == self.state["at"])
        self.assertEqual(self.state["version"], past["version"])
        self.assertEqual(next(d for d in self.drafts if d["id"] == "m05")["action"], "unchanged")
        self.assertEqual(past["suggestions"], [])

    def test_prior_candidates_preserved_and_cost_visible(self):
        report = impact.audit()
        methods = report["methods"]
        self.assertEqual(methods["revised"]["lines"], 12)
        self.assertEqual(methods["three"]["original"]["fp"], 3)
        self.assertEqual(methods["revised"]["strict"]["fp"], 3)
        self.assertEqual(methods["simple"], methods["revised"])
        for case in report["cases"]:
            self.assertLessEqual(set(case["methods"]["previous"]), set(case["methods"]["revised"]))
            self.assertLessEqual(set(case["holds"]), set(case["methods"]["previous"]))
