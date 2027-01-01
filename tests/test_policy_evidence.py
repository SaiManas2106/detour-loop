import unittest
from unittest.mock import patch

from policy_evidence import supplement
from passage_support import Decision
from single_passage import Evidence
from tools.review_parts import review


class PolicyTests(unittest.TestCase):
    def test_keep_each_decision_when_signals_disagree(self):
        for result in (Decision("inspect", "a", "support"), Decision("ask", basis="ask")):
            with patch("policy_evidence.inspect", return_value=(result, {})), \
                 patch("policy_evidence.assess", return_value=Decision("abstain")):
                new = supplement("Where can I board?", {"a": "A", "b": "B"}, {}, {}, {}, {})
                self.assertEqual(new, result)

    def test_implicit_requires_two_leads(self):
        lines = {"a": "Passengers must use the ramp.", "b": "Refunds are available at noon."}
        evidence = dict.fromkeys(lines, Evidence("unresolved", 0, .6))
        with patch("policy_evidence.inspect", return_value=(Decision("abstain"), evidence)), \
             patch("policy_evidence.assess", return_value=Decision("abstain")):
            def match(rival):
                return supplement("Where can I board?", lines, {"a": (1, 3), "b": (1, rival)},
                                  {"a": 0, "b": 0}, {"a": .6, "b": -2}, {"a": .72, "b": .71})
            self.assertEqual(match(0).line, "a")
            self.assertIsNone(match(3).line)
            lines["a"] = "At the east side."
            self.assertIsNone(match(0).line)

    def test_show_earlier_reference_after_topic_veto(self):
        def read(q, lines):
            return ({"a": (4, 5), "b": (-4, -6)}, {"a": 4, "b": -4},
                    {"a": -4, "b": -4}, {"a": .5, "b": .4})
        args = ("Can I take a bike?", {"a": "Bikes can use the rack.", "b": "Town map."}, ["a"], read)
        original = review(*args)
        self.assertEqual(original["current"]["whole"]["suggestion"], "a")
        self.assertEqual(original["current"]["guidance"], "inspect")
        result = review(*args, compare_policy=True)
        self.assertEqual(result["current"]["standalone"]["suggestion"], "a")
        self.assertIsNone(result["current"]["whole"]["suggestion"])
        self.assertIn("a", result["current"]["cited_ids"])
        self.assertIsNone(result["current"]["additional"])
