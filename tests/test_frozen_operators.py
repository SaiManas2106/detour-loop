"""No human responses. Artificial votes exercise privacy and consensus boundaries."""
from copy import deepcopy
import json
import unittest

from tools import frozen_operators as operators, number_edits as edits, operator_panel as reviews


class FirstReadingTests(unittest.TestCase):
    def test_denominators_are_empty_even_with_diagnostics(self):
        rows = operators.locked()
        observed = json.loads(operators.RESULTS.read_bytes())
        c = operators.primary(rows, observed)
        self.assertEqual((c["n"], c["current_correct"], c["current_extra"], c["current_missed"]), (2, 0, 0, 0))
        self.assertEqual(operators.field.decision(c), "insufficient evidence")
        observed["campus"]["readings"]["current"]["passenger"] = ["3", "5"]
        self.assertEqual(operators.primary(rows, observed), c)

    def test_every_lost_link_matters(self):
        gate = operators.field.decision
        row = dict(current_correct=95, before_correct=95, current_extra=5, current_missed=1, lost=0)
        self.assertEqual(gate(row), "meets sample target")
        for change in (dict(lost=1), dict(current_extra=6), dict(before_correct=96)):
            self.assertEqual(gate(row | change), "miss")

    def test_unmatched_operator_fails(self):
        with self.assertRaises(ValueError):
            operators.primary([], {})


class ReviewTests(unittest.TestCase):
    @staticmethod
    def sheets():
        key = next(k for k, v in reviews.catalog().items() if v["key"] == "chafford")
        return [dict(version=reviews.panel.VERSION, slot=slot, session=token * 32, answers={
            key: dict(passenger="none", closed="?", condition="no", decision="clarify")
        }) for slot, token in [("A", "1"), ("B", "2")]]

    def test_municipal_votes_stay_separate_and_retest_uses_frozen_reader(self):
        items = reviews.catalog()
        self.assertEqual(len({r['lang'] for r in items.values()}), 12)
        cases = {r["key"]: key for key, r in items.items()}
        a, b = self.sheets()
        for sheet in (a, b):
            sheet["answers"][cases["lacerda22"]] = dict(passenger="3,4", closed="1,2",
                                                         condition="?", decision="clarify")
        result = reviews.tally([a, b], independent=True, score=True)
        self.assertEqual(result["coverage"]["pt"]["paired"], 1)
        self.assertEqual(result["coverage"]["pt"]["absent"], 1)
        self.assertEqual(result["agreements"]["municipal / other direct"]["passenger"]["current_missed"], 2)
        self.assertEqual(result["agreements"]["second / new operators"]["passenger"]["current_missed"], 0)
        label, readings = reviews.outputs()[cases["mckim-first"]]
        self.assertTrue(label.startswith("retest / "))
        self.assertEqual(readings["current"]["passenger"], ["2"])

    def test_blind_catalog_and_different_sessions(self):
        self.assertEqual(len(reviews.catalog()), 184)
        self.assertEqual(reviews.check_pilot(), (6, 6))
        for key in ('"expected"', '"affected"', '"readings"', '"finding"', '"agency"'):
            self.assertNotIn(key, reviews.form())
        a, b = self.sheets()
        with self.assertRaises(ValueError):
            reviews.tally([a, b | {"session": a["session"]}])
        with self.assertRaises(ValueError):
            reviews.tally([a, a])

    def test_coverage_cannot_score(self):
        a, b = self.sheets()
        self.assertIsNone(reviews.tally([a, b])["agreements"])
        for ss, flag in [([a], True), ([a, b], False)]:
            with self.assertRaises(ValueError):
                reviews.tally(ss, independent=flag, score=True)

    def test_no_vote_text_or_source_identifiers_in_summary(self):
        a, b = self.sheets()
        result = reviews.tally([a, b], independent=True, score=True)
        for token in [a["session"], b["session"], *a["answers"], "chafford"]:
            self.assertNotIn(token, json.dumps(result))
        group = result["agreements"]["second / new operators"]
        self.assertEqual(group["passenger"]["current_exact"], 1)
        self.assertEqual(group["passenger"]["current_correct"], 0)
        self.assertNotIn("current_exact", group["closed"])

    def test_dispute_or_unsure_is_never_an_empty_reference(self):
        a, b = self.sheets()
        for value, key in [("?", "unsure"), ("12", "conflict")]:
            next(iter(b["answers"].values()))["passenger"] = value
            result = reviews.tally([a, b], independent=True, score=True)
            group = result["agreements"]["second / new operators"]["passenger"]
            self.assertEqual(group[key], 1)
            self.assertNotIn("current_correct", group)

    def test_independent_labels_override_builder(self):
        a, b = self.sheets()
        for s in (a, b):
            next(iter(s["answers"].values()))["passenger"] = "900"
        result = reviews.tally([a, b], independent=True, score=True)
        self.assertEqual(result["agreements"]["second / new operators"]["passenger"]["current_missed"], 1)


class NumberEditsTests(unittest.TestCase):
    def test_all_controls_and_substitutions(self):
        rows = json.loads(edits.RESULTS.read_bytes())
        self.assertEqual(len(rows), 209)
        totals = edits.summarize(rows)
        self.assertEqual(totals["lift_blocked"] + totals["address_changed"], 123)
        self.assertEqual([r["status"] for r in edits.demo()["cases"]], ["hold", "changed", "hold", "same"])

    def test_reject_omission_insertion_and_category_swap(self):
        rows = json.loads(edits.RESULTS.read_bytes())
        changed = deepcopy(rows)
        changed[1]["kind"] = "address"
        for bad in (rows[1:], rows + [rows[-1]], changed):
            with self.assertRaises(ValueError):
                edits.summarize(bad)

    def test_unchanged_control_can_be_a_conflict(self):
        row = edits.demo()["cases"][2]
        self.assertEqual((row["was"], row["blocked"], row["disputed"]), (None, ["858"], ["858"]))
        self.assertEqual(list(edits.variants({"id": 0, "expected": ["858"]}, "858")), [(None, "original")])

    def test_source_mismatch_fails_before_edits(self):
        with self.assertRaises(ValueError):
            list(edits.trials(edits.references()[0], "Altered notice."))
