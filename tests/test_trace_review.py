import json
import unittest
from contextlib import redirect_stdout
from io import StringIO

from tools.review_parts import EXAMPLES, example, review, show_trace


class TraceReviewTests(unittest.TestCase):
    def test_examples_are_opt_in_and_use_one_read_per_question(self):
        for name in EXAMPLES:
            q, lines, selected, stored = example(name)
            for withdrawn in lines:
                with self.subTest(case=name, removed=withdrawn):
                    seen = set()

                    def read(text, original):
                        self.assertEqual(lines, original)
                        self.assertNotIn(text, seen)
                        seen.add(text)
                        return stored(text, original)

                    ordinary = review(q, lines, selected, stored, withdrawn)
                    result = review(q, lines, selected, read, withdrawn, trace_parts=True)
                    state = result.pop("trace")
                    self.assertEqual(ordinary, result)
                    self.assertTrue(state["manual_review_required"])
                    self.assertNotIn(withdrawn, state["after"]["suggestions"])
                    self.assertEqual(len(seen), 3)
                    for text in [q, *lines.values()]:
                        self.assertNotIn(text, json.dumps(state, ensure_ascii=False))

    def test_practice_message_distinguishes_retention_from_a_missing_answer(self):
        q, lines, selected, stored = example("N31")
        state = review(q, lines, selected, stored, "orchard04", trace_parts=True)["trace"]
        buf = StringIO()
        with redirect_stdout(buf):
            show_trace(q, state)
        self.assertIn("earlier reference orchard05", buf.getvalue())
        self.assertIn("source removed", buf.getvalue())
        self.assertEqual(state["after"]["suggestions"], [None, "orchard05"])

    def test_unsplit_question_is_not_two_suggestions(self):
        q, lines, selected, stored = example("N31")
        result = review("Can I use a lift?", lines, selected, lambda t, l: stored(q, l), trace_parts=True)
        self.assertIsNone(result["trace"])
        self.assertIn("experimental_whole", result["current"])
        self.assertTrue(result["manual_review_required"])

    def test_implied_policy_keeps_original_decision_separate(self):
        question = "Can we bring a stroller?"
        lines = {"a": "Only folded pushchairs are accepted on board.", "b": "All coats must be stored."}
        signals = [{"a": (-1.3, .52), "b": (-.63, -3.2)}, {"a": .68, "b": -2.4},
                   {"a": 3.4, "b": .2}, {"a": .74, "b": .64}]
        result = review(question, lines, ["a"], lambda t, l: signals, withdraw="a", trace_parts=True)
        current = result["current"]
        self.assertEqual(current["experimental_whole"]["basis"], "implied_agreement")
        self.assertEqual(current["experimental_whole"]["suggestion"], "a")
        self.assertIsNone(current["standalone"]["suggestion"])
        self.assertNotIn("a", current["cited_ids"])
        self.assertIsNone(result["after"]["experimental_whole"]["suggestion"])
