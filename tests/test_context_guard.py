from unittest import TestCase
from unittest.mock import patch

from context_guard import issues, times, verify
from passage_support import Decision


class ContextGuardTests(TestCase):
    def test_clock_scope_including_overnight(self):
        self.assertEqual(times("at 2 in the afternoon"), [840])
        self.assertEqual(times("12 am and 12 pm"), [0, 720])
        span = "Staff are there between 10 pm and 2 am."
        for value, wrong in (("11 pm", False), ("00:30", False), ("noon", True)):
            self.assertEqual("time_scope" in issues("Can I visit at "+value+"?", "", span), wrong)

    def test_changed_variant_direction_and_place(self):
        self.assertIn("service_variant", issues("Where is the express?", "Express at B", "Local at B"))
        self.assertIn("opposite_direction", issues("Can I enter?", "Use A", "Exit at B"))
        self.assertIn("lost_referent", issues("Where is that coach?", "Airport coach at B",
                                              "Beach coach at A", "Can I bring a pet on the airport coach?"))
        self.assertNotIn("lost_referent", issues("Where is that coach?", "Airport coach at B",
                                                 "Beach coach at A"))

    def test_answer_need_not_repeat_question_word(self):
        lost = issues("Where do I reserve?", "See where to book here.", "Book online.")
        self.assertNotIn("missing_place", lost)

    def test_still_present_is_not_rejudged(self):
        lines = {"a": "Breakfast only.", "b": "The doors shut.", "c": "Other notices."}
        signals = tuple(dict.fromkeys(lines, 0) for _ in range(4))
        choice = Decision("inspect", "b")
        with patch("context_guard.decide", return_value=(choice, choice)):
            result = verify("Is there food?", lines, signals, dict.fromkeys(lines, "partial"), "a")
            self.assertIs(result.checked, choice)
        with self.assertRaises(ValueError):
            verify("Is there food?", lines, signals, {}, "gone")

    def test_removed_text_cannot_supply_positive_support(self):
        lines = {"a": "Lunch and parking.", "b": "Parking.", "c": "Other."}
        prior, current = Decision("inspect", "a"), Decision("inspect", "b")
        signals = (dict.fromkeys(lines, (-1, -2)), *(dict.fromkeys(lines, 0) for _ in range(3)))
        with patch("context_guard.decide", side_effect=[(prior, prior), (current, current)]) as call:
            result = verify("Do you offer lunch?", lines, signals, dict.fromkeys(lines, "partial"), "a")
            self.assertNotIn("a", call.call_args.args[1])
            self.assertEqual(result.checked.status, "abstain")
            self.assertIsNone(result.checked.line)
