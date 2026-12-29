from copy import deepcopy
from collections import Counter
import json
import unittest

from tools import field_panel as panel


class IndependentReviewTest(unittest.TestCase):
    def setUp(self):
        items = panel.catalog()
        keys = [k for k, v in items.items() if v["batch"] == "actions"]
        self.a = dict(version=panel.VERSION, slot="A", session="a"*32, answers={
            key: dict(passenger="none", closed="none", condition="yes", decision="clarify")
            for key in keys[:3]})
        self.b = dict(deepcopy(self.a), slot="B", session="b"*32)
        self.keys = keys

    def test_scoring_needs_two_sessions_and_an_explicit_attestation(self):
        for other, flag in ((self.a, True), (self.b, False),
                            (dict(self.b, session=self.a["session"]), True)):
            with self.assertRaises(ValueError):
                panel.compare(self.a, other, independent=flag)

    def test_agreement_is_per_question_and_only_on_matching_sources(self):
        a, b = self.a, self.b
        x, y, z = self.keys[:3]
        b["answers"].pop(z)
        b["answers"][x].update(condition="no", passenger="07,3")
        a["answers"][x].update(passenger="3,07")
        b["answers"][y].update(condition="?", closed="24")
        score = panel.compare(a, b, independent=True)["actions"]
        self.assertEqual((score["paired"], score["one_only"], score["absent"]), (2, 1, 7))
        self.assertEqual(score["condition"], dict(agree=0, conflict=1, unsure=1))
        self.assertEqual(score["passenger"]["agree"], 2)
        self.assertEqual(score["passenger"]["current_miss"], 2)
        self.assertEqual(score["closed"]["conflict"], 1)
        self.assertEqual(score["decision"]["clarify"], 2)
        self.assertNotIn(x, json.dumps(score))
        self.assertNotIn("session", json.dumps(score))

    def test_reject_unknown_sources_identifiers_and_malformed_submissions(self):
        for raw in ("A1,A1", "3-9", "name@example.com", "", "7.2", 7):
            with self.assertRaises(ValueError):
                panel.ids(raw)
        with self.assertRaises(ValueError):
            panel.validate(dict(self.a, name="X"), panel.catalog())
        with self.assertRaises(ValueError):
            panel.validate(dict(self.a, answers={"f"*64: {}}), panel.catalog())
        with self.assertRaises(ValueError):
            panel.unique([("a", 1), ("a", 2)])

    def test_coverage_is_blind_and_separate_from_scoring(self):
        x = self.keys[0]
        self.b["answers"].pop(x)
        coverage = panel.coverage(self.a)
        self.assertEqual(sum(r["one_only"] for r in coverage.values()), 3)
        self.assertEqual(sum(r["paired"] for r in coverage.values()), 0)
        partial = panel.coverage(self.a, self.b)
        self.assertEqual(sum(r["paired"] for r in partial.values()), 2)
        self.assertEqual(sum(r["one_only"] for r in partial.values()), 1)
        self.assertEqual(sum(r["absent"] for r in partial.values()), 92)
        self.assertNotIn(x, json.dumps(partial))
        self.assertNotIn("condition", json.dumps(partial))
        with self.assertRaises(ValueError):
            panel.coverage(self.a, self.a)

    def test_agreed_changes_count_gains_and_reversals_separately(self):
        items = panel.catalog()
        versions = [k for k, v in items.items() if v["batch"] == "advice" and v["lang"] == "pt"]
        for sheet in (self.a, self.b):
            sheet["answers"] = {key: dict(passenger="none", closed="none", condition=answer,
                                          decision="clarify")
                                for key, answer in zip(versions, ("yes", "no"), strict=True)}
        score = panel.compare(self.a, self.b, independent=True)["advice"]
        self.assertEqual(score["condition"]["only_current"], 1)
        self.assertEqual(score["condition"]["only_before"], 1)
        self.assertEqual(score["passenger"]["both_exact"], 2)
        self.assertEqual(score["decision"]["clarify"], 2)

    def test_blank_form_separates_first_readings_from_eligible_passages(self):
        items = panel.catalog()
        self.assertEqual(Counter(i["batch"] for i in items.values()),
                         dict(multilingual=16, linked=14, actions=10, advice=20, cues=19, nordic=16))
        self.assertEqual(len({i["lang"] for i in items.values()}), 12)
        html = panel.form()
        for text in ('"expected"', '"recommendations"', '"current"', '"sha256"', "https://", "fetch("):
            self.assertNotIn(text, html)
        self.assertIn("default-src 'none'", html)
        self.assertEqual(panel.ids("A-01,02"), ("02", "A-01"))
