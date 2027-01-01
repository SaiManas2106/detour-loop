"""The offline comparison must not edit a selection or suppress a review prompt."""
import io
import json
import sys
import unittest
from unittest.mock import patch
from contextlib import redirect_stdout, redirect_stderr

from tools import inspect_gaps as trial
from tools import gap_eval as study


class InspectGapTests(unittest.TestCase):
    def test_preview_scores_once_and_removes_the_withdrawn_evidence(self):
        for name, removed in trial.practice.CASES.items():
            q, lines, sel, scores, spans = trial.practice.example(name)
            checks = trial.editor.locked("gap-demo", trial.DEMO)[name]
            calls = []
            def read(values):
                def run(question, passages):
                    calls.append(list(passages))
                    return values
                return run
            result = trial.preview(q, lines, sel, scores, read(spans), read(checks), removed)
            diff = result.pop("withdrawal")
            self.assertEqual(calls, [list(lines), list(lines)])
            self.assertEqual(result, trial.recorded(name, omit=True))
            self.assertEqual(diff["before"], trial.recorded(name)["comparisons"])
            self.assertEqual(diff["newly_suggested"], {})
            self.assertIn(removed, lines)
            self.assertNotIn(removed, result["review"]["visible"])

    def test_preview_cannot_replace_selected_or_unknown_source(self):
        q, lines, sel, scores, _ = trial.practice.example("bike")
        for removed in (*sel, "unknown"):
            with self.assertRaises(ValueError):
                trial.preview(q, lines, sel, scores, None, None, removed)

    def test_incomplete_preview_is_unavailable_without_hiding_editor(self):
        q, lines, sel, scores, spans = trial.practice.example("bike")
        r = trial.preview(q, lines, sel, scores, lambda *_: spans, lambda *_: {}, "rack")
        self.assertFalse(r["withdrawal"]["comparison_available"])
        self.assertEqual(r["status"], "reader_unavailable")
        self.assertEqual(r["comparisons"], {})
        self.assertEqual(r["review"], trial.recorded("bike", omit=True)["review"])

    def test_examples_keep_editor_and_selected_ids(self):
        for name, line in trial.practice.CASES.items():
            for omit in (True, False):
                with self.subTest(case=name, omit=omit):
                    q, lines, sel, scores, spans = trial.practice.example(name, omit)
                    control = trial.practice.check(q, lines, sel, scores, lambda *_: spans)
                    result = trial.recorded(name, omit)
                    self.assertEqual(result["review"], control["review"])
                    self.assertEqual(result["status"], "compared")
                    self.assertTrue(result["manual_review_required"])
                    rows = result["comparisons"]
                    self.assertEqual(rows["previous"]["suggestion"], control["suggestion"])
                    self.assertEqual(rows["previous"]["status"], control["status"])
                    self.assertEqual(rows["full"]["suggestion"], None if omit else line)
                    if omit:
                        self.assertEqual(rows["full"]["status"], "abstain" if name == "receipt" else "ask")

    def test_control_skips_new_model(self):
        with patch.object(trial, "Judge", side_effect=AssertionError):
            result = trial.recorded("bike", omit=True, light=True)
        a = result["comparisons"]
        self.assertEqual(set(a), {"previous", "compact"})
        self.assertEqual(a["previous"]["status"], "abstain")
        self.assertEqual(a["compact"]["status"], "ask")

    def test_reader_failure_preserves_existing_review(self):
        q, lines, chosen, scores, spans = trial.practice.example("assist")
        earlier = trial.recorded("assist")
        def broken(*args):
            raise OSError("private detail")
        for a, b in ((broken, broken), (lambda *_: spans, broken), (lambda *_: spans, lambda *_: {})):
            result = trial.inspect(q, lines, chosen, scores, a, b)
            self.assertEqual(result["review"], earlier["review"])
            self.assertEqual(result["status"], "reader_unavailable")
            self.assertNotIn("full", result["comparisons"])
            self.assertNotIn("private detail", json.dumps(result))

    def test_one_line_cannot_be_a_detection(self):
        q, lines, chosen, scores, _ = trial.practice.example("bike")
        only = chosen[0]
        r = trial.inspect(q, {only: lines[only]}, chosen, {only: scores[only]}, None, None)
        self.assertEqual(r["status"], "need_two_lines")
        self.assertFalse(r["comparisons"])

    def test_private_cli_rejects_malformed_input_without_echo(self):
        args = ["inspect_gaps", "--stdin", "--models", "unused"]
        buf, err = io.StringIO(), io.StringIO()
        with patch.object(sys, "argv", args), patch.object(sys, "stdin", io.TextIOWrapper(io.BytesIO(b"secret"))):
            with redirect_stdout(buf), redirect_stderr(err), self.assertRaises(SystemExit) as exc:
                trial.main()
        self.assertEqual(exc.exception.code, 2)
        self.assertNotIn("secret", buf.getvalue()+err.getvalue())

    def test_precision_must_be_defined_and_pass_before_rounding(self):
        self.assertFalse(study.meets(0, 0))
        self.assertFalse(study.meets(9499, 10000))
        self.assertTrue(study.meets(19, 20))

    def test_a_withheld_answer_cannot_leak_into_the_result(self):
        q, lines, chosen, scores, spans = trial.practice.example("assist")
        ids = ["booking", "entrance", "platform"]
        checks = trial.editor.locked("gap-demo", trial.DEMO)["assist"]
        arrays = [[mapping[k] for k in ids] for mapping in (lines, scores, spans, checks)]
        def rivals():
            return study.scenario(q, *arrays, study.CONTEXTS["rivals"])
        before = rivals()
        self.assertEqual(before[2][1], "ask")
        for data in arrays:
            data[0] = None
        self.assertEqual(before, rivals())
