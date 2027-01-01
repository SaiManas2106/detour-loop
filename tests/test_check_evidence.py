import io
import json
from unittest import TestCase
from unittest.mock import patch

from tools import check_evidence as app


class EvidenceInterfaceTests(TestCase):
    def test_editing_a_draft_recomputes_without_changing_review(self):
        for name in app.CASES:
            for omit in (True, False, True):
                with self.subTest(name=name, omit=omit):
                    q, lines, chosen, scores, spans = app.example(name, omit)
                    expected = app.editor.decision(q, lines, chosen, scores, coverage=True)
                    result = app.check(q, lines, chosen, scores, lambda *_: spans)
                    self.assertEqual(result["review"], expected)
                    self.assertTrue(result["manual_review_required"])
                    self.assertEqual(result["review"]["selected"], tuple(chosen))
                    for text in [q, *lines.values()]:
                        self.assertNotIn(text, json.dumps(result))
                    status = ("ask" if name == "assist" else "abstain") if omit else "inspect"
                    self.assertEqual(result["status"], status)
                    self.assertEqual(result["suggestion"], None if omit else app.CASES[name])

    def test_failed_or_partial_reader_never_reports_missing_evidence(self):
        q, lines, chosen, scores, _ = app.example("assist", True)
        review = app.editor.decision(q, lines, chosen, scores, coverage=True)
        for reader in (lambda *_: {}, lambda *_: dict.fromkeys(lines, float("nan")), app.installed("absent-test-models")):
            result = app.check(q, lines, chosen, scores, reader)
            self.assertEqual(result["review"], review)
            self.assertEqual(result["status"], "reader_unavailable")
            self.assertIsNone(result["suggestion"])
        k = chosen[0]
        result = app.check(q, {k: lines[k]}, chosen, {k: scores[k]}, lambda *_: self.fail())
        self.assertEqual(result["status"], "need_two_lines")

    def test_private_cli_protects_raw_text(self):
        q, lines, chosen, scores, margins = app.example("assist", True)
        raw = json.dumps(dict(question=q, lines=lines, selected=chosen)).encode("utf-8")
        with patch.object(app.sys, "argv", ["test", "--stdin", "--models", "test"]), \
                patch.object(app.sys, "stdin") as source, patch("sys.stdout", new_callable=io.StringIO) as out, \
                patch.object(app.Verifier, "open") as model, \
                patch.object(app, "installed", return_value=lambda *_: margins):
            source.buffer = io.BytesIO(raw)
            model.return_value.scores.return_value = scores
            app.main()
        self.assertEqual(json.loads(out.getvalue())["status"], "ask")
        for text in [q, *lines.values()]:
            self.assertNotIn(text, out.getvalue())

    def test_preview_keeps_new_hits_visible_and_marks_their_origin(self):
        q = "Where do I board the shuttle?"
        lines = {"gate": "Board at the main gate.", "hall": "The ticket office is in the main hall.",
                 "desk": "The desk closes at noon."}
        scores = {"gate": (6, 12), "hall": (1, 4), "desk": (-6, -12)}
        spans = {"gate": 8, "hall": 2, "desk": -5}
        read = lambda question, current: {k: spans[k] for k in current}
        preview = app.minus_one(q, lines, ["desk"], scores, read, "gate")
        self.assertTrue(preview["withdrawal"]["newly_suggested"])
        self.assertEqual(preview["withdrawal"]["prior_suggestion"], "gate")
        self.assertEqual(preview["suggestion"], "hall")
        self.assertEqual(preview["review"]["selected"], ("desk",))
        self.assertIn("gate", lines)
        self.assertNotIn("gate", preview["review"]["visible"])
        same = app.minus_one(q, lines, ["desk"], scores, read, "hall")
        self.assertFalse(same["withdrawal"]["newly_suggested"])
        for invalid in ("desk", "missing"):
            with self.assertRaises(ValueError):
                app.minus_one(q, lines, ["desk"], scores, read, invalid)

    def test_missing_reader_cannot_fabricate_a_change(self):
        q, lines, chosen, scores, _ = app.example("assist")
        result = app.minus_one(q, lines, chosen, scores, lambda *_: {}, "booking")
        self.assertFalse(result["withdrawal"]["comparison_available"])
        self.assertNotIn("newly_suggested", result["withdrawal"])
