"""Check the same frozen examples through both editor entry points."""
import unittest
from unittest.mock import Mock

from tools import citation_desk as desk, review_question as editor


class BookingEditorTests(unittest.TestCase):
    def setUp(self):
        self.demo = editor.locked("booking-demo", editor.BOOKING_DEMO)
        self.lines = self.demo["lines"]

    def args(self, case):
        q, chosen = self.demo["questions"][case]
        return q, self.lines, [chosen], self.demo["scores"][case]

    def test_action_and_timing_are_different(self):
        old = editor.decision(*self.args("need"), intent=True)
        self.assertEqual(old["outside"], ("advance notice",))
        need, limit, opened = [editor.decision(*self.args(k), booking=True) for k in ("need", "limit", "open")]
        for result in (need, limit, opened):
            self.assertTrue(result["manual_review_required"])
            self.assertNotIn("fare_trial", result)
        self.assertEqual(need["selected"], old["selected"])
        self.assertEqual(need["visible"], old["visible"])
        self.assertEqual(need["context_only"], ("timing",))
        self.assertEqual(need["explained"], ("advance notice",))
        self.assertFalse(need["outside"])
        self.assertEqual(limit["selected"], need["selected"])
        self.assertEqual(limit["outside"], ("advance notice",))
        self.assertEqual(limit["extra_for_detail"], ("timing",))
        self.assertEqual(limit["evidence_types"]["driver"], ())
        self.assertEqual(limit["evidence_types"]["timing"], ("booking window",))
        self.assertEqual(opened["requested"], ("booking window",))
        self.assertFalse(opened["outside"])
        self.assertFalse(opened["missing"])
        with self.assertRaises(ValueError):
            editor.decision(*self.args("need"), fares=True, booking=True)

    def test_desk_agrees_and_keeps_context(self):
        for case in editor.BOOKING_EXAMPLES:
            q, lines, chosen, scores = self.args(case)
            verifier = Mock()
            verifier.scores.return_value = scores
            shown = []
            check, _ = desk.present(verifier, q, lines, chosen, shown.append, booking=True)
            result = editor.decision(q, lines, chosen, scores, booking=True)
            self.assertEqual(check.outside, result["outside"])
            self.assertEqual(check.missing, result["missing"])
            self.assertIn("Likely request · " + result["requested"][0], shown)
            if case != "open":
                self.assertIn(self.lines["timing"], " ".join(shown))
            verifier.scores.assert_called_once_with(q, lines)

    def test_unavailable_model_keeps_the_ordinary_prompt(self):
        q, lines, chosen, _ = self.args("need")
        verifier = Mock()
        verifier.scores.side_effect = ValueError()
        shown = []
        check, _ = desk.present(verifier, q, lines, chosen, shown.append, booking=True)
        self.assertIn("advance notice", check.outside)
        self.assertIn("Check the full draft manually", " ".join(shown))
