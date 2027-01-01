from unittest import TestCase
from unittest.mock import Mock

from detail_review import review
from subject_review import expand, gaps


class SubjectTest(TestCase):
    def test_remedies_and_alternate_phrasing(self):
        for question, reply in (
            ("What if my dog has no carrier?", "Ask the driver for a loan unit."),
            ("How can I board without identification?", "A supervisor can confirm your name."),
            ("Is there a meal?", "We cater for dietary requests."),
            ("Can I bring an animal?", "No."),
            ("Can I pay by card?", "Yes, of course you may."),
            ("How can I book?", "Purchase a ticket online."),
            ("Do you have step-free entry?", "The exit has a ramp."),
        ):
            self.assertFalse(gaps(question, reply, (-2, -8), -9))

    def test_preserve_earlier_warnings_and_mixed_support(self):
        q = "Can my dog travel on the train?"
        lines = {"a": "The driver can take cash.", "b": "Pets are allowed in the last carriage."}
        scores = dict.fromkeys(lines, (-2, -7))
        read = Mock(return_value=-7)
        base = review(q, lines, ["a", "b"], scores)
        self.assertEqual(expand(base, q, lines, scores, read), base)
        base = review(q, lines, ["a"], scores)
        new = expand(base, q, lines, scores, read)
        self.assertTrue(new.paired)
        self.assertEqual(new.checks.missing, ("support for animals",))
        self.assertEqual(base.visible, new.visible)
        self.assertEqual(base.scoped, new.scoped)
        read.reset_mock()
        self.assertIs(expand(new, q, lines, scores, read), new)
        read.assert_not_called()

    def test_any_positive_signal_or_invalid_output(self):
        q, t = "Are dogs allowed?", "Tickets are available at kiosks."
        for pair, margin in (((0, -4), -4), ((-1, 0), -4), ((-1, -8), 0)):
            self.assertFalse(gaps(q, t, pair, margin))
        with self.assertRaises(ValueError):
            gaps(q, t, (-1, -8), float("nan"))
