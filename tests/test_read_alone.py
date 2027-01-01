import io
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from tools import read_alone as app
from tools import single_search as shift
from evidence_parts import parts


class ReadAloneTests(unittest.TestCase):
    def test_practice_keeps_current_editor(self):
        for name, line in app.trial.practice.CASES.items():
            for omitted in (True, False):
                checked = app.recorded(name, omitted)
                old = app.trial.recorded(name, omitted)
                self.assertEqual(checked["review"], old["review"])
                self.assertEqual(checked["previous"], old["comparisons"]["compact"])
                self.assertEqual(checked["candidate"]["suggestion"], None if omitted else line)
                self.assertTrue(checked["manual_review_required"])
                self.assertFalse(checked["compare_together"])

    def test_invalid_checks_never_mean_absent(self):
        q, lines, sel, scores, spans = app.trial.practice.example("assist")
        result = app.review(q, lines, sel, scores, lambda *_: (spans, {}))
        self.assertEqual(result["status"], "unavailable")
        self.assertNotIn("candidate", result)
        self.assertEqual(result["review"], app.trial.recorded("assist")["review"])

    def test_coordinated_fragments(self):
        self.assertEqual(parts("Where do I go, and who can help?"), ("Where do I go", "who can help?"))
        for q in ["When and where?", "Are bikes and bags allowed?",
                  "Where can I board and how much is it and where can I pay?"]:
            self.assertFalse(parts(q))

    def test_n49_keeps_both_parts_even_when_whole_is_weak(self):
        data, _, state = shift.searches()
        q, lines = data["N49"]
        records = {q: shift.stored("single-search.json")["N49"]}
        split = shift.stored("single-parts.json")
        for i, part in enumerate(parts(q), 1):
            records[part] = split["N49."+str(i)]

        def columns(question):
            return [{k: row[i] for k, row in records[question].items()} for i in range(3)]

        def read(text, passages, current):
            return columns(text) if current is None else columns(text)[1:]

        result = app.review(q, lines, list(lines), columns(q)[0], read)
        self.assertEqual(result["guidance"], "read_together")
        self.assertEqual(result["candidate"]["status"], "ask")
        self.assertEqual(result["whole"], {"m06": "weak", "m01": "weak"})
        self.assertEqual(result["fragments"], [{"m06": "weak", "m01": "unresolved"},
                                               {"m06": "unresolved", "m01": "weak"}])
        self.assertEqual(result["review"]["selected"], tuple(lines))
        self.assertEqual(state["trials"]["m01"]["reopened"], ["phone", "poster"])

    def test_bad_private_input_has_no_echo(self):
        out, err = io.StringIO(), io.StringIO()
        stdin = io.TextIOWrapper(io.BytesIO(b"private-text"))
        with patch.object(sys, "stdin", stdin), patch.object(sys, "argv", ["alone", "--stdin", "--models", "unused"]):
            with redirect_stdout(out), redirect_stderr(err), self.assertRaises(SystemExit) as exc:
                app.main()
            self.assertEqual(exc.exception.code, 2)
            self.assertNotIn("private-text", out.getvalue()+err.getvalue())

    def test_no_answer_without_link_to_recorded_ranking(self):
        data = {"one": ("How can I board?", {"a": "Use the lift.", "b": "Last exit."})}
        with self.assertRaises(ValueError):
            shift.statuses(data, {"one": {"b": [], "a": []}})
