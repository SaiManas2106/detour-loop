from unittest import TestCase

from passage_support import Decision
from reading_order import crosscheck, inspect, Reading
from tools.manual_crosscheck import example, review, time_checks


class ReadingOrderTests(TestCase):
    def test_request_remains_and_weak_passage_is_unverified(self):
        results = []
        example("W13.2", results.append, include_weak=True)
        text = "\n".join(results)
        self.assertIn("Original decision remains / ask", text)
        self.assertIn("Read first / orchard09", text)
        self.assertIn("Weak support", text)
        self.assertIn("Unverified text", text)
        self.assertIn("Previous question for context", text)

    def test_weak_choice_stays_hidden_unless_requested(self):
        results = []
        example("W13.2", results.append)
        text = "\n".join(results)
        self.assertIn("Original decision remains / ask", text)
        self.assertIn("No passage cleared", text)
        self.assertNotIn("orchard09", text)
        self.assertNotIn("Unverified text", text)

    def test_no_replacement_or_auto_approval(self):
        for status in ("ask", "abstain", "inspect"):
            out = []
            initial = Decision(status, "x" if status == "inspect" else None)
            self.assertIsNone(crosscheck(initial, Reading("y", True, ("y","z")), out.append))
            self.assertEqual(initial.status, status)
            if status == "inspect":
                self.assertNotIn("Read first / y", out)
            else:
                self.assertIn("Also compare / z", out)

    def test_clock_conflict_opens_a_comparison_with_the_warning_intact(self):
        out = []
        example("W10.2", out.append)
        text = "\n".join(out)
        self.assertIn("Original decision remains / abstain", text)
        self.assertNotIn("Read first / canal09", text)
        self.assertIn("canal09 / Check the cutoff", text)
        self.assertIn("canal10 / The stated interval includes", text)
        self.assertIn("twice an hour", text)

    def test_time_bounds_do_not_establish_availability(self):
        lines = {"a":"Closed from 11 pm until 1 am.", "b":"Desk opens after 9 am."}
        self.assertIn("includes", time_checks("At 00:30?", lines)["a"])
        self.assertIn("boundary", time_checks("At 1 am?", lines)["a"])
        self.assertIn("misses", time_checks("At 8 am?", lines)["a"])
        self.assertIn("Check the start", time_checks("At 8 am?", lines)["b"])
        self.assertFalse(time_checks("From 3 pm to 5 pm?", lines))
        self.assertFalse(time_checks("At 8 pm?", {"a":"Until midnight."}))

    def test_ties_and_private_text(self):
        q = "Is the ferry accessible?"
        texts = ["The ferry is private.", "A ferry crossing costs extra."]
        ids = ["f1", "f2"]
        outputs = []
        for order in (ids, ids[::-1]):
            lines = {k: texts[ids.index(k)] for k in order}
            signals = (dict.fromkeys(lines, (0, 0)), *(dict.fromkeys(lines, 0) for _ in range(3)))
            alignment = dict.fromkeys(lines, [.6,.5,.4,.6])
            outputs.append(inspect(q, lines, signals, alignment))
            out = []
            review(q, lines, signals, dict.fromkeys(lines, "partial"), alignment, out.append)
            self.assertNotIn("ferry", "\n".join(out))
            with self.assertRaises(ValueError):
                inspect(q, lines, signals, {})
        self.assertEqual(outputs[0], outputs[1])
