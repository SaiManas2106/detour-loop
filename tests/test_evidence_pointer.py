import unittest

from evidence_pointer import locate


class PointerTests(unittest.TestCase):
    def setUp(self):
        self.lines = {"x": "Simply show your phone at the gate.", "y": "Open the gate map to find your platform.",
                      "z": "The office is closed."}
        self.scores = {"x": (-1, 4), "y": (1, 0), "z": (-3, -6)}
        self.spans = {"x": 1, "y": 0, "z": -5}

    def test_independent_votes_and_order(self):
        q = "Is a paper copy necessary?"
        a = locate(q, self.lines, self.scores, self.spans)
        self.assertEqual(a.line, "x")
        self.assertEqual(a.votes, ("relevance", "answer span"))
        self.assertEqual(a, locate(q, dict(reversed(self.lines.items())), self.scores, self.spans))

    def test_ties_low_support_and_trip_conflict(self):
        q = "Is a printed ticket necessary?"
        self.assertIsNone(locate(q, self.lines, self.scores, dict(self.spans, y=1)))
        self.assertIsNone(locate(q, self.lines, dict(self.scores, x=(-1, 1)), self.spans))
        self.assertIsNone(locate(q, self.lines, dict(self.scores, x=(-1, -1), y=(1, -9)),
                                 dict(self.spans, x=-1, y=-8)))
        self.assertIsNone(locate("Where do I board route 71?", dict(self.lines, x="Take route 54 at the gate."),
                                 self.scores, self.spans))

    def test_partial_or_invalid_snapshot(self):
        for margins in ({"x": 1}, dict(self.spans, z=float("nan")), dict(self.spans, x=False)):
            with self.assertRaises(ValueError):
                locate("Review this", self.lines, self.scores, margins)
