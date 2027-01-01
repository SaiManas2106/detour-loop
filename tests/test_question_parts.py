import math
import unittest
from unittest.mock import patch

from question_parts import scope, combine, assess
from passage_support import Decision
from single_passage import Evidence


class PartTests(unittest.TestCase):
    def test_explicit(self):
        for question in ("Where can I board, and can I bring a bicycle?",
                         "Where can I board? Can I bring a bicycle?",
                         "Where can I board; do children pay?"):
            got = scope(question)
            self.assertEqual(len(got.parts), 2)
            self.assertFalse(got.linked)
        self.assertEqual(len(scope("Do dogs ride? How much is parking? Where do we board?").parts), 3)

    def test_uncertain(self):
        self.assertFalse(scope("Does the boat carry bikes and cars?").parts)
        self.assertFalse(scope("When and where can I board?").parts)
        self.assertFalse(scope("Can I book or must I queue?").parts)
        for q in ["Where do we board? What if it rains?", "If I pay, can I board and how early can I leave?",
                  "Can I book? If so, how do I pay?", "Is parking free? How much?"]:
            self.assertTrue(scope(q).linked)

    def test_invalid_topic(self):
        for arg in ({}, {"a": math.inf}, {"a": 2}, {"a": False}):
            with self.assertRaises(ValueError):
                assess("Can I go?", {"a": "yes"}, {}, {}, {}, arg)

    def test_indirect(self):
        q = "How do I board the ferry?"
        for order in ["ab", "ba"]:
            l = {k: "Use the ramp." if k == "a" else "No food." for k in order}
            ev = dict.fromkeys(l, Evidence("unresolved", 0, 0))
            with patch("question_parts.inspect", return_value=(Decision("abstain"), ev)):
                def run(v):
                    return assess(q, l, {"a": (1, 3), "b": (0, 0)}, dict.fromkeys(l, 0), {"a": 4, "b": 1}, v)
                self.assertEqual(run({"a": .8, "b": .7}).line, "a")
                self.assertIsNone(run({"a": .8, "b": .8}).line)
                l["a"] = "Yes, use the ramp."
                self.assertIsNone(run({"a": .8, "b": .7}).line)

    def test_weak_topic_requires_second_signal(self):
        for check, topic, expected in ((-3, .50, None), (0, .50, "a"), (-3, .70, "a")):
            with patch("question_parts.inspect", return_value=(Decision("inspect", "a"), {})):
                got = assess("Where is parking?", {"a": "A", "b": "B"}, {}, {}, {"a": check},
                             {"a": topic, "b": .99})
                self.assertEqual(got.line, expected)

    def test_map_keeps_whole_and_both_halves(self):
        with patch("question_parts.assess", side_effect=[Decision("ask"), Decision("inspect", "A"),
                                                        Decision("inspect", "B")]):
            got = combine("Where is parking? How much is luggage?", {}, lambda *_: ())
            self.assertEqual(got["cited_ids"], ["A", "B"])
            self.assertEqual(got["whole"]["status"], "ask")
            self.assertEqual(got["guidance"], "read_together")
            self.assertTrue(got["manual_review_required"])
        with patch("question_parts.assess", side_effect=[Decision("inspect", "B"), Decision("abstain"),
                                                        Decision("inspect", "B")]):
            got = combine("Where is parking? How much is luggage?", {}, lambda *_: ())
            self.assertEqual(got["unresolved"], [1])
            self.assertEqual(got["guidance"], "check_missing_parts")

    def test_one_remaining(self):
        for score, chosen in ((.8, "a"), (.6, None)):
            got = assess("Where is parking?", {"a": "Parking is by the ramp."}, {"a": (5, 9)},
                         {"a": 6}, {"a": 6}, {"a": score})
            self.assertEqual(got.line, chosen)
