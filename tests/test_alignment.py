import math
from unittest import TestCase
from unittest.mock import patch

from aligned_evidence import assess, features
from passage_support import Decision
from tools.alignment_review import explain, example
from tools.review_replacement import recorded


class AlignmentTests(TestCase):
    def setUp(self):
        self.lines = {"a": "The lift closes at noon.", "b": "The bus runs every hour."}
        self.signals = (dict.fromkeys(self.lines, (0, 0)), *(dict.fromkeys(self.lines, 0) for _ in range(3)))
        self.labels = dict.fromkeys(self.lines, "partial")
        self.vectors = dict.fromkeys(self.lines, [.6, .5, .4, .6])

    def evaluate(self, old, scores):
        with patch("aligned_evidence.decide", return_value=(old, old)), \
                patch("aligned_evidence.linear", side_effect=scores):
            return assess("When does the lift close?", self.lines, self.signals, self.labels, self.vectors)

    def test_no_new_citation_on_conflict_or_multiple_possible_answers(self):
        for old in (Decision("inspect", "a"), Decision("ask"), Decision("abstain")):
            before, after, values = self.evaluate(old, [3, 3])
            self.assertIs(before, after)
            self.assertEqual(len(values), 2)
        ask = Decision("ask")
        self.assertEqual(self.evaluate(ask, [5, -5])[1], ask)

    def test_recover_one_relevant_passage_but_require_topical_support(self):
        old = Decision("abstain")
        self.assertEqual(self.evaluate(old, [1, -3])[1].line, "a")
        self.labels["a"] = "unrelated"
        self.assertEqual(self.evaluate(old, [1, -3])[1], old)

    def test_no_override_based_on_score_alone(self):
        self.labels["a"] = "unrelated"
        self.assertEqual(self.evaluate(Decision("inspect", "a"), [-5, 1])[1].line, "a")
        self.assertEqual(self.evaluate(Decision("inspect", "b"), [3, -5])[1].line, "b")
        self.labels["b"] = "unrelated"
        revised = self.evaluate(Decision("inspect", "b"), [3, -5])[1]
        self.assertEqual(revised, Decision("abstain", basis="check_subject"))

    def test_current_signals_only_and_no_unpublished_text(self):
        out = []
        explain("When does the lift close?", self.lines, self.signals, self.labels, self.vectors, emit=out.append)
        self.assertNotIn("lift", "\n".join(out))
        self.assertNotIn("Experiment", "\n".join(out))
        with self.assertRaises(ValueError):
            assess("When?", self.lines, self.signals, self.labels, {})
        with self.assertRaises(ValueError):
            features("When?", "At noon.", (1, 0), 0, 0, [0, math.nan, 0, 1])

    def test_withdrawal_does_not_change_surviving_scores(self):
        out = []
        full = example("W04.1", emit=out.append)[2]
        _, revised, remaining = example("W04.1", "forge07", True, emit=out.append)
        del full["forge07"]
        self.assertEqual(remaining, full)
        self.assertIsNone(revised.line)
        with self.assertRaises(ValueError):
            example("W04.1", "missing", emit=out.append)

    def test_known_indirect_loss_blocks_release(self):
        q, lines, *_ = recorded("W13.2")
        before, after, _ = example("W13.2", list(lines)[2], True, emit=lambda s: None)
        self.assertEqual(before.line, "orchard09")
        self.assertIsNone(after.line)
