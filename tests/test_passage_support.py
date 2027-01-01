import unittest

from passage_support import compare, features, linear, WEIGHTS


class SupportTests(unittest.TestCase):
    def setUp(self):
        self.lines = {"left": "We offer a later train.", "right": "Tickets are available at the office."}
        self.question = "Can I board with a bicycle?"

    def run_check(self, scores, spans):
        s = dict(zip(self.lines, scores))
        m = dict(zip(self.lines, spans))
        first = compare(self.question, self.lines, s, m)
        other = compare(self.question, dict(reversed(self.lines.items())), s, m)
        self.assertEqual(first, other)
        return first

    def test_strong_relative_vote_can_have_no_absolute_support(self):
        from evidence_pointer import locate
        a, b = (-7, -15), (-14, -30)
        spans = (0, -9)
        old = locate(self.question, self.lines, dict(zip(self.lines, (a, b))), dict(zip(self.lines, spans)))
        self.assertIsNotNone(old)
        result = self.run_check((a, b), spans)
        self.assertEqual(result.status, "ask")
        self.assertIsNone(result.line)

    def test_uncertainty_is_not_a_request_or_an_answer(self):
        result = self.run_check(((0, 0), (0, 0)), (0, 0))
        self.assertEqual((result.status, result.line), ("abstain", None))

    def test_preserve_clear_vote_and_conflicts(self):
        self.lines["left"] = "Bicycles may travel on the train on Fridays."
        s, spans = ((4, 8), (-4, -8)), (8, -8)
        self.assertEqual(self.run_check(s, spans).line, "left")
        self.question = "Can I board with a bicycle on Tuesday?"
        result = self.run_check(s, spans)
        self.assertEqual((result.status, result.line), ("abstain", None))

    def test_absolute_support_is_monotone_in_each_score(self):
        self.assertEqual(len(WEIGHTS), 4)
        scores = [linear(features([x, x], x), WEIGHTS) for x in (-9, -1, 0, 1, 9)]
        self.assertEqual(scores, sorted(scores))
        self.assertTrue(all(w > 0 for w in WEIGHTS[1:]))
        self.assertEqual(features((100, 100), 100), [1, 3, 3, 3])

    def test_invalid_inputs_cannot_trigger_operator_requests(self):
        for v in [float("nan"), float("inf"), True, "unknown"]:
            with self.assertRaises(ValueError):
                features((1, 2), v)
        with self.assertRaises(ValueError):
            compare(self.question, self.lines, {}, {})
