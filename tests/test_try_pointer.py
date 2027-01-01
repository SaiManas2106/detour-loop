import io
import json
from unittest import TestCase
from unittest.mock import patch

from tools import try_pointer as trial


class PointerInterfaceTests(TestCase):
    def test_suggestion_never_changes_selection_or_warnings(self):
        for case, key in (("adult", None), ("window", "window"), ("arrival", "window"),
                          ("print", "paper"), ("sunday", "seat")):
            with self.subTest(case=case):
                args = trial.example(case)
                q, lines, chosen, scores = args
                expected = trial.editor.decision(*args, coverage=True)
                output = trial.inspect(*args, trial.recorded(case))
                self.assertEqual(expected, output["review"])
                self.assertEqual(output["suggestion"], key)
                self.assertEqual(output["status"], "inspect" if key else "abstain")
                self.assertTrue(output["manual_review_required"])
                for passage in [q, *lines.values()]:
                    self.assertNotIn(passage, json.dumps(output))

    def test_independent_reader_failure_keeps_the_review(self):
        args = trial.example("adult")
        expected = trial.editor.decision(*args, coverage=True)
        for reader in (lambda q, lines: {}, trial.installed("absent-test-models")):
            result = trial.inspect(*args, reader)
            self.assertEqual(result["status"], "reader_unavailable")
            self.assertIsNone(result["suggestion"])
            self.assertEqual(result["review"], expected)
            self.assertTrue(result["review"]["missing"])

    def test_private_cli_never_echoes_a_draft(self):
        q, lines, chosen, scores = trial.example("print")
        data = json.dumps(dict(question=q, lines=lines, selected=chosen)).encode("utf-8")
        with patch.object(trial.sys, "argv", ["test", "--stdin", "--models", "test"]), \
                patch.object(trial.sys, "stdin") as source, patch("sys.stdout", new_callable=io.StringIO) as out, \
                patch.object(trial.Verifier, "open") as model, \
                patch.object(trial, "installed", return_value=trial.recorded("print")):
            source.buffer = io.BytesIO(data)
            model.return_value.scores.return_value = scores
            trial.main()
        raw = out.getvalue()
        self.assertEqual(json.loads(raw)["suggestion"], "paper")
        for passage in [q, *lines.values()]:
            self.assertNotIn(passage, raw)

    def test_singleton_never_calls_reader(self):
        q, lines, chosen, scores = trial.example("adult")
        k = chosen[0]
        result = trial.inspect(q, {k: lines[k]}, chosen, {k: scores[k]}, lambda *_: self.fail())
        self.assertEqual(result["status"], "need_two_lines")
        self.assertIsNone(result["suggestion"])
