from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from citation_watch import ReviewBook
from tools import answer_eval, request_eval, request_audit
from tools import citation_desk as desk, citation_run, review_question as editor, semantic_practice


class TrialTest(unittest.TestCase):
    def test_operator_studies_and_excluded_sides(self):
        initial, last = request_audit.trials()
        self.assertEqual((initial["n"], initial["excluded"]), (95, 13))
        self.assertEqual((last["n"], last["excluded"]), (80, 18))
        self.assertFalse(request_eval.previous.previous.target(last))
        sides = request_audit.every_side()
        self.assertEqual((sides["D"], sides["I"], sides["U"]), (98, 93, 5))
        self.assertEqual((sides["after_I"], sides["after_D"]), (55, 13))

    def test_grading_swaps_and_loss_cannot_hide_behind_gain(self):
        decisions = [(True, False), (False, True)]
        flags = request_eval.outcome("ID", decisions)
        self.assertEqual(flags, request_eval.outcome("DI", decisions[::-1]))
        self.assertEqual((flags["lost"], flags["added_false"]), (1, 1))
        self.assertFalse(request_eval.previous.previous.target(dict(hits=100, false=0, lost=1)))
        self.assertTrue(request_eval.previous.previous.target(dict(hits=95, false=5, lost=0)))
        self.assertFalse(request_eval.previous.previous.target(dict(hits=949, false=51, lost=0)))

    def test_truncated_extra_rows_and_nonboolean_flags_are_rejected(self):
        rows = json.loads(answer_eval.RECORD.read_bytes())
        broken = deepcopy(rows)
        broken["hokuto"].pop()
        with self.assertRaises(ValueError):
            answer_eval.grade(broken)
        rows["community"][0]["challenge"][0][1] = 0
        with self.assertRaises(ValueError):
            answer_eval.grade(rows)

    def test_no_source_order_or_key_in_inference(self):
        q, a, b = "What does a bike ticket cost?", "Bike tickets cost €3.", "Bike racks are red."
        x, y = (2, 4), (-2, -3)
        with patch.object(answer_eval, "KEY", None), patch.object(request_eval, "KEY", None):
            result = answer_eval.flags(q, a, b, x, y)
            self.assertEqual(result, [False, False, False])
            self.assertEqual(answer_eval.flags(q, b, a, y, x), [True, True, True])

    def test_only_one_set_of_prompts_for_a_multi_detail_request(self):
        q = "How much is a pass and how much notice is required to book?"
        msgs = []
        check, second = desk.present(semantic_stub(), q, {"a": "Use the desk.", "b": "Passes cost $5."},
                                     ["a"], msgs.append, intent=True)
        self.assertIn("price or fee", check.outside)
        self.assertFalse(second)

    def test_bike_draft_and_private_result_contain_no_input_text(self):
        demo = editor.locked("role-demo", editor.DEMO)
        for kind, (q, known) in demo["questions"].items():
            for selected in demo["lines"]:
                with self.subTest(kind=kind, selected=selected):
                    result = editor.decision(q, demo["lines"], [selected], demo["scores"][kind], intent=True)
                    self.assertTrue(result["manual_review_required"])
                    self.assertEqual(result["requested"], (kind,))
                    self.assertIn(selected, result["visible"])
                    self.assertNotIn(q, json.dumps(result))
                    for text in demo["lines"].values():
                        self.assertNotIn(text, json.dumps(result))
                    if known == selected:
                        self.assertFalse(result["missing"])
                        self.assertFalse(result["compare"])
                    if kind == "cost" and selected == "purpose":
                        self.assertEqual(result["compare"], "quote")


def semantic_stub():
    from semantic_review import Verifier
    return Verifier([lambda q, line: 1, lambda q, line: 1])


class IntentDeskTest(unittest.TestCase):
    def setUp(self):
        data, saved = citation_run.inputs()
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.book = ReviewBook(Path(temp.name)/"test.sqlite", data["pools"], data["questions"], "recorded")
        self.addCleanup(self.book.close)
        self.lookup = lambda row, *_: saved[row["id"]]
        self.verifier = semantic_practice.Recorded()
        self.log = []
        self.key = "pierQ05"

    def run_desk(self, read):
        desk.choices(self.book, self.key, self.lookup, read, self.log.append, self.verifier, intent=True)

    def test_same_choice_reuses_warning_but_must_confirm_again_on_reopen(self):
        def read(prompt):
            if "Cite line" in prompt:
                return " ".join(self.book.view(self.key)["first_read"])
            self.assertIn("VERIFIED", prompt)
            return ""
        for _ in range(2):
            self.log.clear()
            self.run_desk(read)
            self.assertEqual(sum("No matching detail for" in line for line in self.log), 1)
            self.assertIn("size or clearance", " ".join(self.log))
            self.assertFalse(self.book.view(self.key)["cited"])

    def test_changed_selection_rechecks_sources(self):
        answers = iter(["pier04", ""])
        self.run_desk(lambda _: next(answers))
        self.assertEqual(sum("No matching detail for" in line for line in self.log), 2)
        self.assertFalse(self.book.view(self.key)["cited"])

    def test_concurrent_withdrawal_defeats_same_selection_confirmation(self):
        def read(prompt):
            if "Cite line" in prompt:
                return " ".join(self.book.view(self.key)["first_read"])
            self.assertIn("VERIFIED", prompt)
            self.book.event("retire", "pier04", 0, False)
            return "VERIFIED"
        with self.assertRaisesRegex(ValueError, "Stale review"):
            self.run_desk(read)
        self.assertFalse(self.book.view(self.key)["cited"])

    def test_no_scores_means_detail_checks_still_run(self):
        with patch.object(self.verifier, "scores", side_effect=ValueError("private")):
            answers = iter(["pier04", ""])
            self.run_desk(lambda _: next(answers))
        msg = " ".join(self.log)
        self.assertIn("Comparison unavailable.", msg)
        self.assertIn("size or clearance", msg)
        self.assertNotIn("private", msg)
        self.assertFalse(self.book.view(self.key)["cited"])
