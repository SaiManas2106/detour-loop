import math
import unittest

from single_passage import STRONG, inspect, verify
from tools import inspect_gaps as practice


class SinglePassageTest(unittest.TestCase):
    def test_strong_rival_cannot_change_individual_result(self):
        q = "Where should I check in?"
        lines = {"a": "Cash only.", "b": "At the main office."}
        scores = {"a": [-5, -12], "b": [5, 12]}
        spans = {"a": -8, "b": 8}
        checks = {"a": -4, "b": 4}
        _, all_rows = inspect(q, lines, scores, spans, checks)
        self.assertEqual(all_rows["a"].status, "weak")
        self.assertEqual(all_rows["b"].status, "corroborated")
        for k in lines:
            _, one = inspect(q, *({k: x[k]} for x in (lines, scores, spans, checks)))
            self.assertEqual(one[k], all_rows[k])
        _, rev = inspect(q, dict(reversed(lines.items())), scores, spans, checks)
        self.assertEqual(all_rows, rev)

    def test_negative_threshold_and_short_direct_reply(self):
        def status(t, v):
            return verify("Can a bicycle travel?", t, [-5, -15], -8, v).status
        self.assertEqual(status("Food costs extra.", -STRONG), "weak")
        self.assertEqual(status("Food costs extra.", -STRONG+.01), "unresolved")
        self.assertEqual(status("Yes.", -10), "unresolved")

    def test_missing_or_invalid_model_is_not_a_gap(self):
        lines = {"a": "Limited service."}
        for checks in [{}, {"a": math.nan}, {"a": True}, {"a": 3, "b": 3}]:
            with self.assertRaises(ValueError):
                inspect("What time?", lines, {"a": [1, 2]}, {"a": 1}, checks)

    def test_practice_and_no_runner_up(self):
        for name, known in practice.practice.CASES.items():
            for omit in (False, True):
                q, lines, sel, scores, spans = practice.practice.example(name, omit)
                checks = practice.editor.locked("gap-demo", practice.DEMO)[name]
                d, rows = inspect(q, lines, scores, spans, {k: checks[k] for k in lines})
                self.assertEqual(d.line, None if omit else known)
                self.assertEqual(set(rows), set(lines))

    def test_fail_closed_on_empty_question(self):
        with self.assertRaises(ValueError):
            verify(" ", "First stop.", (3, 5), 4, 8)
