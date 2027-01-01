from unittest import TestCase
from unittest.mock import Mock

from answerability import margin, checked
from support_review import baseline, conflict, review


class SupportTest(TestCase):
    def setUp(self):
        self.q = "Can I take my bicycle?"
        self.a = "You can reserve your seat online."
        self.s = (-2, -7)
        self.reader = Mock(return_value=-7.0)

    def test_multiple_weak_competitors_cannot_authorize_each_other(self):
        lines = {"a": self.a, "b": "The driver can accept cash."}
        scores = dict.fromkeys(lines, self.s)
        for selected in (["a"], ["b"], ["b", "a"]):
            before = baseline(self.q, lines, selected, scores)
            after = review(self.q, lines, selected, scores, self.reader)
            self.assertFalse(before.paired)
            self.assertTrue(after.paired)
            self.assertEqual(after.checks.missing, ("support for cycles",))
            self.assertEqual(before.visible, after.visible)
            self.assertEqual(before.scoped, after.scoped)

    def test_complementary_line_or_positive_score_blocks_an_extra_prompt(self):
        lines = {0: self.a, 1: "We allow bikes on the luggage rack."}
        for order in ((0, 1), (1, 0)):
            args = self.q, lines, order, {0: self.s, 1: self.s}
            self.assertEqual(review(*args, self.reader), baseline(*args))
        for scores in ((0, -6), (-3, 0), (1, -8), (-4, 4)):
            self.assertFalse(conflict(self.q, self.a, scores, -8))
        for span in (0, 3):
            self.assertFalse(conflict(self.q, self.a, self.s, span))

    def test_short_indirect_and_compound_responses(self):
        for q, text in (
            (self.q, "No."), (self.q, "Bikes can use the side door."),
            ("When can I borrow a wheelchair?", "Mobility equipment is available until 7pm."),
            ("What are your operating times?", "Our doors open at 08:00."),
            ("Can I take a bike and where is the office?", "The sales office accepts cash."),
        ):
            self.assertFalse(conflict(q, text, self.s, -8))

    def test_do_not_suppress_prior_prompt_or_call_reader_unnecessarily(self):
        args = "How much is a bicycle ticket?", {0: self.a}, [0], {0: self.s}
        before = baseline(*args)
        self.assertTrue(before.paired)
        self.assertEqual(before, review(*args, self.reader))
        self.reader.assert_not_called()

    def test_invalid_or_unavailable_values_cannot_trigger_a_decision(self):
        for v in (None, float("nan"), True, float("inf")):
            with self.assertRaises(ValueError):
                conflict(self.q, self.a, self.s, v)
        with self.assertRaises(ValueError):
            checked(b"wrong file", "tokenizer.json")


class ReaderTest(TestCase):
    def test_context_only_and_correct_span_order(self):
        # Even very strong question and padding tokens cannot constitute an answer.
        self.assertEqual(margin([1, 99, 2, 8, 77], [2, 99, 8, 1, 77], [None, 0, 1, 1, None]), 7)
        self.assertEqual(margin([6, 1, 1], [6, 2, 3], [None, 1, 1]), -8)

    def test_span_length_and_validation(self):
        start = [0, 8] + [0]*32
        end = [0]*33 + [9]
        self.assertEqual(margin(start, end, [None]+[1]*33), 9)
        for ids in ([None, 0], [1, 1], [None, 1, None, 1]):
            with self.assertRaises(ValueError):
                margin([0]*len(ids), [0]*len(ids), ids)
        with self.assertRaises(ValueError):
            margin([0, float("nan")], [0, 2], [None, 1])
