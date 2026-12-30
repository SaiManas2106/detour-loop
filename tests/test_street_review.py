"""Synthetic responses for validation only. Never read a human reply here."""
from copy import deepcopy
import json
import unittest

from tools import operator_panel, street_review as street


class StreetTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = street.locked()
        cls.results = json.loads(street.RESULTS.read_bytes())

    def test_control_and_reciprocal_directions_stay_separate(self):
        counts = street.verify(self.cases, self.results)
        self.assertEqual(street.field.decision(counts["detroit"]["passenger"]), "insufficient evidence")
        for group in ("detroit", "buffalo"):
            for role in ("affected", "passenger"):
                for version in street.frozen.VERSIONS:
                    self.assertEqual(counts[group][role][version + "_extra"], 0)
        for version in street.frozen.VERSIONS:
            self.assertEqual(counts["locations"]["millender"][version]["extra_prompt"], 0)
            for k in ("buff-west", "buff-east"):
                self.assertEqual(counts["locations"][k][version]["exact"], 1)
                self.assertEqual(counts["locations"][k][version]["additional_places"], 0)
        self.assertEqual([len(x["hold"]) for x in counts["mapped_states"]], [0, 0, 0, 2])

    def test_missing_or_unconfirmed_destination_does_not_inherit_the_key(self):
        cases = [dict(id="W", source_side="west", unnumbered=True),
                 dict(id="E", source_side="east", unnumbered=True)]
        inputs = [("W", "east side"), ("E", "west side")]
        predictions = {k: {"readings": {"current": dict(places=[[0, 9]], highlights=[[0, 9]])}}
                       for k, _ in inputs}

        def edges(data):
            return street.extracted_edges(cases, data, predictions, "current")

        self.assertTrue(street.scenario(edges(inputs), ["east", "west"])["cycle"])
        self.assertIsNone(edges([("W", "elsewhere"), inputs[1]]))
        predictions["W"]["readings"]["current"]["highlights"] = []
        self.assertIsNone(edges(inputs))
        predictions["W"]["readings"]["current"]["places"] = []
        self.assertIsNone(edges(inputs))

    def test_reject_stale_reading_and_wrong_guide(self):
        stale = deepcopy(self.results)
        stale["millender"]["digest"] = "0"*64
        with self.assertRaises(ValueError):
            street.verify(self.cases, stale)
        with self.assertRaises(ValueError):
            street.guide(street.LABELS)
        with self.assertRaises(ValueError):
            street.replay(self.cases[:1], [("millender", "modified")], set())

    def test_side_is_private_and_needs_independent_agreement(self):
        key = self.cases[1]["sha256"]
        self.assertNotIn('"alternate_side"', operator_panel.form())
        vote = dict(passenger="none", closed="none", condition="?", decision="clarify", side="east")
        sheets = [dict(version=operator_panel.panel.VERSION, slot=slot, session=i*32, answers={key: dict(vote)})
                  for i, slot in [("1", "A"), ("2", "B")]]
        self.assertIsNone(operator_panel.tally(sheets)["agreements"])
        with self.assertRaises(ValueError):
            operator_panel.tally(sheets, score=True)
        for option, field in (("east", "matches_reference"), ("west", "conflict"), ("?", "unsure")):
            sheets[1]["answers"][key]["side"] = option
            bucket = operator_panel.tally(sheets, score=True, independent=True)["agreements"]
            side = bucket["street / other direct"]["side"]
            self.assertEqual(side[field], 1)
            self.assertEqual(side["matches_reference"], int(option == "east"))
        for invalid in ("unknown", "", None):
            sheets[1]["answers"][key]["side"] = invalid
            with self.assertRaises(ValueError):
                operator_panel.tally(sheets)
        del sheets[1]["answers"][key]["side"]
        with self.assertRaises(ValueError):
            operator_panel.tally(sheets)
