import unittest

from evidence_chain import recognize, separate, trace
from question_parts import assess


class EvidenceChainTests(unittest.TestCase):
    def setUp(self):
        self.q = "Tell me about the baggage limit? For wheelchair users, where is the ramp?"
        self.lines = {"limit": "One bag only.", "ramp": "Use the ramp at the west gate."}

    @staticmethod
    def read(q, lines):
        target = "limit" if "baggage" in q else "ramp"
        return tuple({k: a if k == target else b for k in lines}
                     for a, b in [((2, 4), (-3, -9)), (3, -6), (0, -4), (.71, .47)])

    def test_removal_keeps_unchanged_citation_and_flags_the_other(self):
        for k in self.lines:
            result = trace(self.q, self.lines, self.read, k)
            self.assertEqual(result["current"]["suggestions"], ["limit", "ramp"])
            missing = 1 if k == "limit" else 2
            left = 3-missing
            self.assertEqual(result["recheck"], [missing])
            self.assertEqual(result["after"]["unresolved"], [missing])
            self.assertEqual(result["after"]["retained"], [left])
            self.assertNotIn(k, result["after"]["suggestions"])
            self.assertTrue(result["shared_context"])
            self.assertTrue(result["manual_review_required"])

    def test_empty_and_malformed(self):
        for lines in ({}, {None: "x"}):
            with self.assertRaises(ValueError):
                trace(self.q, lines, self.read)
        with self.assertRaises(ValueError):
            trace(self.q, self.lines, self.read, "absent")

    def test_context_is_preserved(self):
        self.assertEqual(separate(self.q).parts, ("Tell me about the baggage limit?",
                                                "For wheelchair users, where is the ramp?"))
        self.assertFalse(separate("Where? What time?").parts)
        self.assertFalse(separate("Where is it? When? Why? How?").parts)
        self.assertIsNone(trace("What time does it open?", self.lines, self.read))

    def test_strict_winner_only_when_old_reader_has_no_answer(self):
        question = "Can we bring a stroller?"
        lines = {"a": "Only folded pushchairs are accepted on board.", "b": "All coats must be stored."}
        signals = [{"a": (-1.3, .52), "b": (-.63, -3.2)}, {"a": .68, "b": -2.4},
                   {"a": 3.4, "b": .2}, {"a": .74, "b": .64}]
        self.assertEqual(assess(question, lines, *signals).status, "abstain")
        self.assertEqual(recognize(question, lines, *signals).line, "a")
        signals[-1]["b"] = .74
        self.assertEqual(recognize(question, lines, *signals).status, "abstain")

    def test_one_shared_source(self):
        result = trace(self.q, {"x": "Only passage."},
                       lambda _, l: ({"x": (4, 8)}, {"x": 4}, {"x": 5}, {"x": .8}), "x")
        self.assertEqual(result["after"]["unresolved"], [1, 2])
        self.assertEqual(result["after"]["retained"], [])
