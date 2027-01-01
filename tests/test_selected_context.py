from unittest import TestCase

from context_guard import Review
from passage_support import Decision
from selected_context import after_selection
from tools.review_replacement import recorded, explain


class ReplacementTests(TestCase):
    def test_only_selected_source_can_trigger_deferral(self):
        old = Decision("inspect", "a")
        new = Decision("inspect", "b")
        for prior in (Decision("abstain"), Decision("ask"), Decision("inspect", "c"), old):
            row = Review(prior, new, Decision("ask"), ("time_scope",))
            choice = after_selection(row, "a")
            if prior == old:
                self.assertEqual(choice, Decision("abstain", basis="confirm_replacement"))
            else:
                self.assertIs(choice, new)

    def test_never_replace_an_unresolved_decision(self):
        for kind in ("ask", "abstain"):
            decision = Decision(kind)
            row = Review(Decision("inspect", "a"), decision, decision, ())
            self.assertIs(after_selection(row, "a"), decision)

    def test_withdrawal_and_private_output(self):
        for part, removed, message in (
            ("W04.1", "forge07", "stated hours"),
            ("W09.1", "canal04", "exit rule"),
            ("W17.1", "summit01", "elevated"),
            ("W15.2", "pier11", "previous question"),
        ):
            with self.subTest(part=part):
                q, lines, signals, labels, lead = recorded(part)
                out = []
                old, revised = explain(q, lines, signals, labels, removed, lead, emit=out.append)
                text = "\n".join(out)
                self.assertIn(message, text)
                self.assertNotIn("Research only", text)
                for private in [q, *lines.values()]:
                    self.assertNotIn(private, text)
                self.assertIsNotNone(old.current.line)
                self.assertNotEqual(old.current.line, removed)
                self.assertEqual(revised.line is None, part != "W15.2")
                with self.assertRaises(ValueError):
                    explain(q, lines, signals, labels, "missing", lead, emit=out.append)

    def test_comparison_and_unchanged_sources(self):
        q, lines, scores, labels, lead = recorded("W04.1")
        before = dict(lines)
        output = []
        review, choice = explain(q, lines, scores, labels, "forge11", lead, fictional=True,
                                 experimental=True, emit=output.append)
        self.assertIn("Research only / no intervention", output)
        self.assertEqual(lines, before)
        self.assertIs(choice, review.current)
        self.assertEqual(review.prior.line, choice.line)
