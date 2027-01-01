import json
import unittest

from tools.review_parts import review, example


class FactReviewTests(unittest.TestCase):
    def test_offsets_are_private_and_bound_to_surviving_sources(self):
        for name in ("N31", "N49", "N54"):
            q, lines, selected, stored = example(name)
            for withdrawn in lines:
                calls = []

                def read(t, current):
                    calls.append(t)
                    return stored(t, current)

                old = review(q, lines, selected, stored, withdrawn, trace_parts=True)
                result = review(q, lines, selected, read, withdrawn, trace_parts=True, facts=True)
                self.assertEqual(len(calls), 3)
                for key in ("current", "after"):
                    comparison = result[key].pop("facts")
                    self.assertTrue(comparison["manual_review_required"])
                    self.assertEqual(len(comparison["parts"]), 2)
                    for row in [comparison["whole"], *comparison["parts"]]:
                        if key == "after":
                            self.assertNotIn(withdrawn, row["sources"])
                            self.assertNotEqual(row["candidate"], withdrawn)
                        for identifier, item in row["sources"].items():
                            if item["span"]:
                                left, right = item["span"]
                                self.assertTrue(0 <= left < right <= len(lines[identifier]))
                    for text in [q, *lines.values()]:
                        self.assertNotIn(text, json.dumps(comparison, ensure_ascii=False))
                self.assertEqual(old, result)

    def test_no_time_borrowed_from_the_route(self):
        outcome = review(*example("N54"), withdraw="summit04", facts=True)
        before = outcome["current"]["facts"]["parts"][0]
        self.assertEqual(before["candidate"], "summit04")
        self.assertEqual(before["sources"]["summit04"]["state"], "candidate_sentence")
        self.assertEqual(before["sources"]["summit05"]["state"], "fact_missing")
        self.assertIsNone(outcome["after"]["facts"]["parts"][0]["candidate"])

    def test_keep_source_visible_when_followup_loses_context(self):
        result = review(*example("N16"), facts=True)
        later = result["current"]["facts"]["parts"][1]
        self.assertEqual(later["previous"], "forge06")
        self.assertEqual(later["candidate"], "forge06")
        self.assertIn("forge06", later["sources"])
        self.assertIn("forge06", result["current"]["cited_ids"])
        self.assertTrue(result["manual_review_required"])

    def test_unrelated_subject_still_withheld(self):
        question = "Do you have parking?"
        lines = {"a": "Yes, pets in a carrier are permitted.", "b": "Plan ahead."}
        signals = ({"a": (4, 8), "b": (-4, -8)}, {"a": 6, "b": -6},
                   {"a": 5, "b": -5}, {"a": .9, "b": .5})
        view = review(question, lines, ["a"], lambda t, l: signals, facts=True)
        row = view["current"]["facts"]["whole"]
        self.assertEqual(row["previous"], "a")
        self.assertEqual(row["reason"], "other_subject")
        self.assertIsNone(row["candidate"])
        self.assertIn("a", row["sources"])
