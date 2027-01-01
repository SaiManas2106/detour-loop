from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import json
from unittest import TestCase
from unittest.mock import patch

from tools import review_question, try_support as trial
from tools import subject_eval, support_eval


class MissingAnswerComparison(TestCase):
    def test_examples_are_advisory_and_preserve_every_field(self):
        for case in trial.CASES:
            q, lines, chosen, scores, margins = trial.example(case)
            read = trial.recorded(q, lines, margins)
            for ids in (chosen, list(lines), list(reversed(lines))):
                current, change = trial.compare(q, lines, ids, scores, read)
                self.assertEqual(current, review_question.decision(q, lines, ids, scores, intent=True))
                self.assertTrue(current["manual_review_required"])
                self.assertTrue(change["available"])
                self.assertEqual(bool(change["added"]), case == "bicycle")
                self.assertEqual(current["selected"], tuple(ids))
            with self.assertRaises(ValueError):
                read("A new question", lines[chosen[0]])

    def test_scoring_error_is_distinct_from_no_warning(self):
        q, lines, chosen, scores, _ = trial.example("bicycle")

        def unavailable(*_):
            raise RuntimeError("private content")
        for missing in (unavailable, None):
            current, trial_status = trial.compare(q, lines, chosen, scores, missing)
            self.assertEqual(current, review_question.decision(q, lines, chosen, scores, intent=True))
            self.assertFalse(trial_status["available"])
            self.assertIsNone(trial_status["trial_warning"])
            self.assertNotIn("private content", str(trial_status))

    def test_private_input_does_not_echo_draft_or_error(self):
        q, lines, chosen, scores, _ = trial.example("bicycle")
        private = "private text not to echo"
        lines["ticket"] += " " + private
        raw = json.dumps(dict(question=q, lines=lines, selected=chosen)).encode()
        out, err = StringIO(), StringIO()
        with patch("sys.argv", ["try_support", "--stdin", "--models", "missing"]), patch("sys.stdin") as stdin, \
                patch.object(trial.Verifier, "open") as existing, patch.object(trial, "Reader", side_effect=ValueError(private)), \
                redirect_stdout(out), redirect_stderr(err):
            stdin.buffer.read.return_value = raw
            existing.return_value.scores.return_value = scores
            self.assertEqual(trial.main(), 2)
        result = json.loads(out.getvalue())
        self.assertNotIn(private, out.getvalue() + err.getvalue())
        self.assertNotIn(q, out.getvalue())
        self.assertTrue(result["editor"]["manual_review_required"])
        self.assertFalse(result["experiment"]["available"])

    def test_new_questions_and_sites_are_disjoint(self):
        first, _ = support_eval.locked()
        second, _ = subject_eval.locked()
        self.assertFalse(set(first["sources"].values()) & set(second["sources"].values()))
        seen = subject_eval.earlier()
        for batch in second["panel"].values():
            for record in batch["rows"]:
                self.assertNotIn(record["normalized"], seen)
                seen.add(record["normalized"])

    def test_release_refuses_a_false_prompt_even_with_net_gains(self):
        pages, labels = subject_eval.locked()
        rows = json.loads(subject_eval.RECORD.read_bytes())
        groups, sides, _, _ = subject_eval.grade(rows, pages, labels)
        c = groups["all"]
        self.assertGreater(c["hits"]*c["old_false"], c["old_hits"]*c["false"])
        self.assertGreater(sides["neither"]["gained"], 0)
        self.assertFalse(subject_eval.release(groups, sides))
        rows["full"][0]["margins"][1] = float("nan")
        with self.assertRaises(ValueError):
            subject_eval.grade(rows, pages, labels)
