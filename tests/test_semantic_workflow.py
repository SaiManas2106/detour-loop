"""The offline test suite uses scores and checksums, never cloud calls or model downloads."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import BytesIO, StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from citation_watch import ReviewBook
from semantic_review import Verifier
from tools import citation_desk as desk, citation_run, review_question as rq
from tools import semantic_audit as audit, semantic_eval as se, semantic_practice as practice


class FrozenPanels(TestCase):
    def test_external_pairs_and_equal_cost_control(self):
        with patch("builtins.print"):
            counts, extras = audit.external()
            total, _ = se.report(rq.locked("scores", audit.EXTERNAL))
        self.assertEqual((counts["same_cost"], counts["recovered"], counts["lost"]), (42, 3, 0))
        self.assertEqual((counts["three_only"], counts["combined_only"]), (3, 3))
        self.assertEqual((len(extras), sum(r[-1] for r in extras)), (6, 3))
        self.assertEqual((total["first"], total["second"], total["abstain"]), (26, 1, 33))
        self.assertEqual((total["clear_first"], total["clear_second"], total["clear_abstain"]), (23, 0, 29))
        self.assertEqual((total["old_gap"], total["new_gap"], total["old_false"], total["new_false"]), (7, 21, 4, 0))
        self.assertEqual((total["two_found"], total["plus_found"], total["matched_found"]), (40, 43, 41))
        self.assertEqual((total["old_found"], total["combined_found"], total["three_found"]), (41, 44, 44))
        self.assertEqual((total["old_lines"], total["combined_lines"], total["three_lines"]), (121, 127, 180))
        self.assertEqual(audit.development(), dict(first=202, abstain=113, mini_first=222, mini_second=2))

    def test_receipt_must_include_every_answer_and_be_unchanged(self):
        with self.assertRaises(ValueError):
            rq.locked("scores", "0"*64)
        data = rq.locked("scores", audit.EXTERNAL)
        site = next(iter(data))
        for bad in ([], data[site][0][:-1], [[0, float("nan")]]*15):
            changed = deepcopy(data)
            changed[site][0] = bad
            with self.assertRaises(ValueError), patch("builtins.print"):
                se.report(changed)
        del data[site]
        with self.assertRaises(ValueError):
            se.report(data)

    def test_inference_has_no_question_index_or_key(self):
        seen = []

        def observe(query, passage):
            seen.append((query, passage))
            return 0.1

        with patch.object(se, "LABELS", None), patch("builtins.print"):
            se.score({"test": [("Where?", "Here"), ("When?", "Today")]}, Verifier([observe, observe]))
        self.assertCountEqual(seen, [(q, a) for q in ("Where?", "When?") for a in ("Here", "Today")]*2)

    def test_new_questions_preserve_times_and_abstentions(self):
        stats, rows = audit.scenarios()
        self.assertEqual((stats["lexical"], stats["combined"], stats["control"], stats["answerable"]), (7, 8, 8, 12))
        self.assertEqual((stats["missing_flagged"], stats["unanswered"], stats["unsupported_semantic_extra"]), (3, 6, 0))
        self.assertEqual((stats["first"], stats["second"], stats["abstain"]), (3, 0, 4))
        for case in ("S01", "S02"):
            self.assertEqual(rows[case]["pair_preference"], "abstain")
            self.assertSetEqual(set(rows[case]["visible"]), {"S1", "S2"})
        self.assertNotEqual(rows["S01"]["needed"], rows["S02"]["needed"])
        self.assertEqual(rows["L01"]["compare"], "L2")
        self.assertIsNone(rows["L05"]["compare"])
        self.assertEqual(rows["L05"]["extra_for_detail"], ("L7",))
        self.assertTrue(all(r["manual_review_required"] for r in rows.values()))

    def test_every_prior_warning_and_line_remains_visible(self):
        result = practice.audit(practice.Recorded())
        selections = result[85]["selections"] + result[60]["selections"]
        self.assertEqual((selections["partial"], selections["partial_hint"], selections["needed_line"],
                          selections["now_complete"], selections["questions_helped"]), (883, 265, 257, 198, 35))
        self.assertEqual((selections["absent"], selections["absent_hint"], selections["absent_held"]),
                         (624, 105, 81))
        self.assertEqual((selections["complete"], selections["complete_hint"]), (197, 0))
        for size, warning, covered, desk_count in ((85, 27, 51, 48), (60, 18, 40, 35)):
            for mode, n in (("desk", desk_count), ("meaning", covered)):
                row = result[size][mode]
                self.assertEqual((row["rows"], row["holds"], row["before"], row["after"]), (size, warning, n, n))

    def test_replay_never_needs_key_or_models(self):
        real = rq.locked

        def guard(name, pin):
            self.assertNotIn("key", name)
            return real(name, pin)

        out = StringIO()
        with patch.object(rq, "locked", guard), patch.object(Verifier, "open", side_effect=AssertionError), \
                patch.object(rq.sys, "argv", ["question", "--case", "L01"]), redirect_stdout(out):
            rq.main()
        self.assertIn("Compare · L2", out.getvalue())
        self.assertIn("Selected · L1", out.getvalue())


class PrivateInput(TestCase):
    def test_silent_input_and_output_contain_no_private_text(self):
        obj = {"question": "Where can I ask for assistance?", "lines": {"A": "Private marker", "B": "Call the desk."},
               "selected": ["A"]}
        stream = BytesIO(json.dumps(obj).encode())
        q, lines, ids = rq.private(stream)
        out = rq.decision(q, lines, ids, {"A": (-4, -1), "B": (2, 1)})
        self.assertEqual(out["compare"], "B")
        self.assertNotIn("Private marker", json.dumps(out))
        self.assertNotIn(q, json.dumps(out))
        self.assertEqual(out["selected"], ("A",))

    def test_reject_duplicate_or_stale_ids_and_invalid_input(self):
        for raw in (b'{"question":"Q","lines":{"A":"1","A":"2"}}',
                    b'{"question":"Q","lines":{"A":"1"},"selected":["B"]}',
                    b'{"question":"Q","lines":{"A":"1"},"selected":["A","A"]}',
                    b'{"question":"Q","lines":{"A":"1"},"selected":null}',
                    b'{"question":"Q","lines":{"bad id":"1"}}', b'{}', b'[]', b'a'*524289):
            with self.assertRaises(ValueError):
                rq.private(BytesIO(raw))


class EditorControl(TestCase):
    def setUp(self):
        data, saved = citation_run.inputs()
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.book = ReviewBook(Path(temp.name)/"test.sqlite", data["pools"], data["questions"], "recorded")
        self.addCleanup(self.book.close)
        self.lookup = lambda row, *_: saved[row["id"]]
        self.verify = practice.Recorded()
        self.output = []

    def choose(self, answers, key="pierQ01"):
        commands = iter(answers)
        desk.choices(self.book, key, self.lookup, lambda _: next(commands), self.output.append, self.verify)

    def test_editor_can_edit_keep_or_defer_without_automatic_insertion(self):
        self.choose(["pier02", "defer"])
        self.assertEqual(self.book.view("pierQ01")["cited"], [])
        self.assertIn("Both models favor", " ".join(self.output))
        self.choose(["pier02", ""])
        self.assertEqual(self.book.view("pierQ01")["cited"], ["pier02"])
        self.choose(["pier02", "edit", "pier04"])
        self.assertEqual(self.book.view("pierQ01")["cited"], ["pier04"])

    def test_old_missing_fact_cannot_be_cleared_even_by_a_strong_hint(self):
        def score(query, text):
            return 5 if "contactless" in text else -5

        self.verify = Verifier([score, score])
        self.choose(["pier04", "", ""], key="pierQ05")
        self.assertIn("Ask the operator", " ".join(self.output))
        self.assertIn("Both models favor", " ".join(self.output))
        self.assertEqual(self.book.view("pierQ05")["cited"], [])

    def test_replay_bound_to_exact_question_and_current_lines(self):
        query = self.book.questions["pierQ01"]["query"]
        texts = {k: v["text"] for k, v in self.book.pools["pier"][0].items()}
        self.assertEqual(self.verify.check(query, texts, ["pier02"]).compare, "pier04")
        for q, lines in ((query+"!", texts), (query, {**texts, "pier04": "New draft"}),
                         (query, {**texts, "new": "New source"})):
            with self.assertRaises(ValueError):
                self.verify.check(q, lines, ["pier02"])
        self.book.event("retire", "pier04", 0, False)
        self.choose(["pier02", ""])
        self.assertNotIn("pier04", " ".join(self.output))
        self.assertEqual(self.book.view("pierQ01")["cited"], ["pier02"])

    def test_change_during_comparison_wins(self):
        def read(prompt):
            if "choose again" in prompt:
                self.book.event("withdraw", "pier02", 0, False)
                return ""
            return "pier02"

        with self.assertRaisesRegex(ValueError, "Stale review"):
            desk.choices(self.book, "pierQ01", self.lookup, read, self.output.append, self.verify)
        self.assertEqual(self.book.view("pierQ01")["cited"], [])

    def test_failure_retains_the_original_confirmation_and_redacts_errors(self):
        with patch.object(self.verify, "check", side_effect=RuntimeError("confidential text")):
            self.choose(["pier04", ""], key="pierQ05")
        self.assertIn("Ask the operator", " ".join(self.output))
        self.assertIn("Comparison unavailable", " ".join(self.output))
        self.assertNotIn("confidential", " ".join(self.output))
        self.assertEqual(self.book.view("pierQ05")["cited"], [])
