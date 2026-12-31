from unittest import TestCase

import answer_roles
import fare_policy
from fare_guard import review
from tools.review_question import FARE_DEMO, decision, locked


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

    def test_comparison_opt_in_never_replaces_the_editor(self):
        example = locked("fare-demo", FARE_DEMO)
        for k, (question, _) in example["questions"].items():
            for selected in example["lines"]:
                args = question, example["lines"], [selected], example["scores"][k]
                current = decision(*args, intent=True)
                self.assertNotIn("fare_trial", current)
                comparison = decision(*args, fares=True)
                trial = comparison.pop("fare_trial")
                self.assertEqual(comparison, current)
                self.assertEqual(answer_roles.review(*args).paired, trial["prior_prompt"])
                self.assertEqual(review(*args).paired, trial["proposed_prompt"])
                self.assertTrue(trial["manual_review_required"])
                self.assertEqual(trial["selected"], current["selected"])
                self.assertTrue(set(current["visible"]) <= set(trial["visible"]))
                self.assertNotIn(question, str(trial))
                for line in example["lines"].values():
                    self.assertNotIn(line, str(trial))

    def test_reduced_noise_does_not_count_as_no_loss(self):
        import json
        from tools import fare_eval, fare_recheck
        from tools.condition_eval import target
        groups, sides, _ = fare_eval.grade(json.loads(fare_recheck.RECORD.read_bytes()), fare_recheck.locked(),
                                           json.loads(fare_recheck.KEY.read_bytes()))
        panel = groups["focus"]
        self.assertEqual((panel["old_false"], panel["false"]), (22, 17))
        self.assertEqual((panel["old_hits"], panel["hits"]), (31, 31))
        self.assertEqual((panel["lost"], panel["gained"]), (1, 1))
        self.assertFalse(target(panel))
        self.assertFalse(target(dict(panel, false=0)))
        self.assertEqual(sides["I"] + sides["D"] + sides["U"], 164)
        self.assertEqual(groups["all"]["n"] + groups["all"]["excluded"], 82)
