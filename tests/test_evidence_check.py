"""Check requests against current source text without station labels or search scores."""
from unittest import TestCase

from evidence_check import assess


class EvidenceTests(TestCase):
    def test_where_the_missing_detail_lives(self):
        question = "What is the weight limit on elevator 53?"
        draft = {"a": "Elevator 53 serves the north hall.", "b": "Elevator 55 can take 600 kg."}
        result = assess(question, draft, ["a", "b"])
        self.assertEqual((result.action, result.missing), ("ask", ("weight limit",)))
        draft["c"] = "Elevator 53 has a posted limit of 750 kg."
        self.assertEqual(assess(question, draft, ["b"]).outside, ("weight limit",))
        self.assertEqual(assess(question, draft, ["c"]).action, "review")
        self.assertEqual(assess(question, draft, []).cues["weight limit"], ("c",))
        del draft["c"]
        with self.assertRaisesRegex(ValueError, "current"):
            assess(question, draft, ["c"])
        self.assertEqual(assess(question, draft, []).action, "ask")

    def test_partial_evidence_keeps_both_reasons(self):
        q = "How wide is lift 12 and what is its weight limit?"
        r = assess(q, {"a": "Lift 12 has 98 cm of clear door space."}, [])
        self.assertEqual(r.action, "ask")
        self.assertEqual(r.missing, ("weight limit",))
        self.assertEqual(r.outside, ("size or clearance",))
        self.assertEqual(assess(q, {"b": "Lift 12 in the lobby is step-free."}, ["b"]).missing,
                         ("size or clearance", "weight limit"))

    def test_do_not_confuse_fares_days_or_dimensions(self):
        cases = [
            ("How much does a pet cost?", "The ride is step-free. Pets travel in carriers.", "ask"),
            ("How much does a pet cost?", "A bike costs £12.", "ask"),
            ("How much does a pet cost?", "Dogs travel free.", "review"),
            ("What time is the last shuttle on Saturday?", "The first shuttle runs weekdays at 6 am.", "ask"),
            ("What time is the last shuttle on Saturday?", "Shuttles run until midnight on Saturday.", "review"),
            ("List the departures side by side.", "Check both timetables.", "review"),
            ("How many people fit in the cabin?", "The cabin has capacity for up to 5 people.", "review"),
            ("Is the door wide enough for a chair?", "The door is numbered 19 in the diagram.", "ask"),
            ("How long does the transfer take?", "Allow 5 extra minutes.", "review"),
        ]
        for q, sentence, action in cases:
            with self.subTest(q=q, sentence=sentence):
                self.assertEqual(assess(q, {"line": sentence}, ["line"]).action, action)

    def test_no_detail_is_not_an_assertion(self):
        self.assertEqual(assess("Which route reaches the lake?", {}, []).cues, {})
        self.assertEqual(assess("What is the fee for a bicycle?", {}, []).action, "ask")
        for text in ("", " ", None, "A"*4100):
            with self.assertRaises(ValueError):
                assess(text, {}, [])
