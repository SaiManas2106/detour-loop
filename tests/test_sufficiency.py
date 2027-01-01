import unittest

from passage_support import Decision
from sufficiency import Assessment, VERY_LOW, LOW, apply, compare, inputs
from tools.review_parts import example


class SufficiencyTests(unittest.TestCase):
    def test_all_weak_requests_evidence_without_promoting_a_runner_up(self):
        weak = Assessment(-4, True, 0)
        old = Decision("inspect", "a")
        self.assertEqual(apply(old, {"a": weak, "b": weak}).status, "ask")
        other = Assessment(3, False, 2)
        result = apply(old, {"a": weak, "b": other})
        self.assertEqual((result.status, result.line), ("abstain", None))
        self.assertEqual(apply(old, {"a": other, "b": weak}), old)

    def test_explicit_requests_survive_and_boundary_is_strict(self):
        old = Decision("ask")
        self.assertIs(apply(old, {1: Assessment(2, False, 0)}), old)
        self.assertEqual(apply(Decision("abstain"), {1: Assessment(VERY_LOW, True, 0)}).status, "abstain")
        self.assertFalse(Assessment(LOW, False, 0).weak)

    def test_missing_word_alone_cannot_drop_indirect_answer(self):
        self.assertFalse(Assessment(.5, True, -1).weak)
        self.assertFalse(Assessment(-.25, True, 1).weak)
        self.assertFalse(Assessment(-.25, False, -1).weak)
        self.assertTrue(Assessment(-.25, True, -1).weak)

    def test_unrelated_passage_or_id_order_does_not_change_absolute_evidence(self):
        q, lines, _, read = example("N54")
        scores = read(q, lines)
        old, decision, full = compare(q, lines, scores)
        self.assertEqual(compare(q, dict(reversed(list(lines.items()))), scores), (old, decision, full))
        k = "summit05"
        _, _, remaining = compare(q, {k: lines[k]}, [{k: v[k]} for v in scores])
        self.assertEqual(remaining, {k: full[k]})

    def test_refuse_incomplete_inputs(self):
        with self.assertRaises(ValueError):
            inputs("Question?", "Reply", (1, 0), 0, float("nan"), .7)
        with self.assertRaises(ValueError):
            inputs("Question?", "Reply", (1, 0), 0, 0, 2)
        with self.assertRaises(ValueError):
            compare("Question?", {"x": "Yes."}, ({}, {}, {}, {}))
        with self.assertRaises(ValueError):
            apply(Decision("inspect", "gone"), {"k": Assessment(.5, True, 2)})
