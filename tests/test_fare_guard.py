from unittest import TestCase

import answer_roles
import fare_policy
from fare_guard import review
from tools.review_question import FARE_DEMO, locked


class FareGuardTest(TestCase):
    def cases(self, q, proposal, other, rival=(1, 1)):
        args = (q, {"mine": proposal, "other": other}, ["mine"], {"mine": (1, 1), "other": rival})
        return tuple(m.review(*args) for m in (answer_roles, fare_policy)) + (review(*args),)

    def test_return_and_group_are_not_interchangeable(self):
        for item in ("return", "round-trip", "one-way"):
            before, proposed, guarded = self.cases(
                f"Do I get a discount if I book a {item} ticket?", "We offer discounts when booking for groups of ten.",
                "There are special offers from time to time.")
            self.assertTrue(before.paired)
            self.assertFalse(proposed.paired)
            self.assertEqual(guarded, before)

    def test_channel_in_same_statement_and_rival_cannot_block_it(self):
        q = "Do I get a discount for booking online?"
        for text in ("You can book online. We offer a discount in person.",
                     "You can book online but we offer discounts at the counter."):
            before, _, guarded = self.cases(q, text, "Group bookings are available.")
            self.assertTrue(guarded.paired)
            self.assertEqual(guarded, before)
        good = "We offer discounts when you book online."
        other = "Groups get discounted fares."
        before, _, guarded = self.cases(q, good, other)
        self.assertTrue(before.paired)
        self.assertFalse(guarded.paired)
        self.assertFalse(guarded.matches["other"])
        self.assertTrue(self.cases(q, good, other, (2, 2))[-1].paired)

    def test_no_new_comparison_on_ties_or_split_votes(self):
        args = ("Does the fare include breakfast?", "There is a station buffet.",
                "Breakfast is included in the ticket.")
        for scores in ((1, 1), (2, 1), (-1, 2), (2, -1), (-1, -1)):
            old, trial, final = self.cases(*args, scores)
            self.assertTrue(trial.paired)
            self.assertFalse(old.paired)
            self.assertEqual(old, final)
        result = self.cases(*args, (2, 2))[-1]
        self.assertEqual(result.compare, "other")
        self.assertIn("mine", result.visible)
        self.assertIn("other", result.visible)

    def test_no_borrowing_booking_conditions(self):
        question = "How far in advance can I book a seat?"
        old, _, new = self.cases(question, "Seats are released six weeks before travel.", "Seats are occupied.")
        self.assertTrue(old.paired)
        self.assertFalse(new.paired)
        self.assertTrue(self.cases(question, "Arrive six hours before travel.", "Seats are occupied.")[-1].paired)

    def test_same_passage_different_requests(self):
        example = locked("fare-demo", FARE_DEMO)
        for k, (question, selected) in example["questions"].items():
            advice = review(question, example["lines"], [selected], example["scores"][k])
            self.assertEqual(advice.scoped.original.selected, (selected,))
            if k == "amount":
                self.assertEqual(advice.checks.action, "expand")
                self.assertIn("rate", advice.visible)
            else:
                self.assertFalse(advice.paired, k)
