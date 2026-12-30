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
        self.assertEqual(sum(r["absent"] for r in partial.values()), 265)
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

    def test_an_agreed_useful_prompt_lost_is_visible_even_against_the_project_label(self):
        items = panel.catalog()
        keys = {v["key"]: k for k, v in items.items() if v["batch"] == "priority"}
        self.assertNotIn("tobi", keys)
        for sheet in (self.a, self.b):
            sheet["answers"] = {keys[name]: dict(passenger="none", closed="none", condition="yes",
                                                decision="hold")
                                for name in ("vy", "trond", "rodne", "sas", "fram")}
        self.b["answers"][keys["sas"]]["condition"] = "?"
        self.a["answers"][keys["fram"]]["condition"] = "no"
        report = panel.compare(self.a, self.b, independent=True)["priority"]
        queue = report["referrals"]
        self.assertEqual((queue["agreed"], queue["lost"], queue["gained"]), (3, 1, 0))
        self.assertEqual(queue["before"]["useful_prompts"], 3)
        self.assertEqual(queue["current"]["useful_prompts"], 1)
        self.assertEqual(queue["current"]["holds"], 1)
        self.assertEqual(report["condition"]["unsure"], 1)
        self.assertEqual(report["condition"]["conflict"], 1)
        for sheet in (self.a, self.b):
            sheet["answers"][keys["vy"]]["condition"] = "no"
        queue = panel.compare(self.a, self.b, independent=True)["priority"]["referrals"]
        self.assertEqual(queue["lost"], 0)
        self.assertEqual(queue["before"]["false_prompts"], 1)
        self.assertEqual(queue["current"]["false_prompts"], 0)

    def test_no_prompt_scores_without_agreement(self):
        x = next(k for k, v in panel.catalog().items() if v["batch"] == "priority")
        for sheet in (self.a, self.b):
            sheet["answers"] = {x: dict(passenger="none", closed="none", condition="?", decision="?")}
        self.assertNotIn("referrals", panel.compare(self.a, self.b, independent=True)["priority"])

    def test_norwegian_assignment_denominator_and_input_are_restricted(self):
        items = panel.catalog(norwegian=True)
        self.assertEqual(len(items), 12)
        self.assertEqual({v["lang"] for v in items.values()}, {"no"})
        with self.assertRaises(ValueError):
            panel.coverage(self.a, norwegian=True)
        self.assertNotIn("nordic-field-", panel.form(norwegian=True))
        for sheet in (self.a, self.b):
            sheet["answers"] = {next(iter(items)): next(iter(sheet["answers"].values()))}
        self.assertEqual(panel.coverage(self.a, self.b, norwegian=True),
                         {"no": dict(absent=11, paired=1, one_only=0)})
        report = panel.compare(self.a, self.b, independent=True, norwegian=True)
        self.assertEqual(report["priority"]["eligible"], 12)
        self.assertEqual(report["priority"]["referrals"]["agreed"], 1)

    def test_full_closure_lists_are_accepted_with_a_limit(self):
        for size in (16, 32):
            names = [str(n) for n in range(1, size + 1)]
            self.assertEqual(panel.ids(",".join(names)), tuple(sorted(names)))
        with self.assertRaises(ValueError):
            panel.ids(",".join(str(n) for n in range(1, 34)))

    def test_blank_form_separates_first_readings_from_eligible_passages(self):
        items = panel.catalog()
        self.assertEqual(Counter(i["batch"] for i in items.values()),
                         dict(multilingual=16, linked=14, actions=10, advice=20, cues=19, nordic=16,
                              priority=20, travel=11, works=19, dated=16, banks=21, sections=22, ranges=26,
                              assignments=15, phases=9, staggered=14))
        self.assertFalse({"shintetsu", "kqroof"} & {i["key"] for i in items.values() if i["batch"] == "phases"})
        exclusions = {"chuo", "osakaclinic"}
        self.assertFalse(exclusions & {i["key"] for i in items.values() if i["batch"] == "assignments"})
        self.assertNotIn("minato", {i["key"] for i in items.values() if i["batch"] == "ranges"})
        self.assertEqual(len({i["lang"] for i in items.values()}), 13)
        html = panel.form()
        for text in ('"expected"', '"recommendations"', '"current"', '"sha256"', "https://", "fetch("):
            self.assertNotIn(text, html)
        self.assertIn("default-src 'none'", html)
        self.assertEqual(panel.ids("A-01,02"), ("02", "A-01"))
