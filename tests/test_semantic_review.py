"""Preserve original sources and guard decisions even on ambiguous, stale or invalid evidence."""
import math
from unittest import TestCase

from semantic_models import checked_file
from semantic_review import LIMIT, Verifier, evaluate, preference, stronger, suggest


class SemanticTests(TestCase):
    def test_strict_agreement_and_a_margin(self):
        for a,b,expected in [
                ((-2, -1), (1, 0), "second"), ((-2, -1), (0.999, 0), "abstain"),
                ((-4, 2), (4, 2), "abstain"), ((-4, -2), (-5, 6), "abstain"),
                ((1, 1), (6, 8), "abstain"), ((0, 3), (-1, -3), "first")]:
            with self.subTest(a=a, b=b):
                self.assertEqual(preference(a,b), expected)
                self.assertFalse(stronger(a,b) and stronger(b,a))

    def test_compares_against_both_selected_lines_and_keeps_them(self):
        scores = {"first": (3, -2), "second": (-2, 1), "third": (1, 7)}
        self.assertIsNone(suggest(scores, ["first", "second"]))
        self.assertEqual(suggest(scores, ["second"]), "third")
        scores["second"] = (-3, -4)
        scores["fourth"] = (4, 7)
        self.assertEqual(suggest(scores, ["second"]), "third")
        self.assertEqual(suggest(scores, ["first", "second"]), "fourth")

    def test_never_clear_a_missing_detail_or_hide_extra_evidence(self):
        q = "How wide is the door and how much is a bus ticket?"
        lines = {"a": "Bus to the museum.", "b": "The bus fare is £3.", "c": "Use the south door."}
        r = evaluate(q, lines, ["a"], {"a": (-4, -2), "b": (-3, -1), "c": (2, 3)})
        self.assertEqual((r.action,r.missing), ("ask", ("size or clearance",)))
        self.assertEqual(r.selected, ("a",))
        self.assertEqual(r.expanded, ("b",))
        self.assertEqual(r.compare, "c")
        self.assertEqual(r.visible, ("a","b","c"))

    def test_invalid_partial_stale_or_nonfinite_evidence_is_never_used(self):
        for value in (None, (True, 1), (1,), ("2", 1), (math.inf, 2), (3, math.nan)):
            with self.assertRaises(ValueError):
                suggest({"a": (1,4), "b": value}, ["a"])
        for ids in ([],["b"],["a","a"]):
            with self.assertRaises(ValueError):
                suggest({"a": (2,3)}, ids)
        with self.assertRaises(ValueError):
            evaluate("When?", {"a":"Spring"}, ["a"], {"a":(1,2), "old":(2,7)})
        with self.assertRaises(ValueError):
            checked_file(b"incomplete", "qnli", "tokenizer.json")

    def test_restart_text_changes_and_withdrawals_have_no_stale_comparison(self):
        calls = []
        def model(q,t):
            calls.append((q,t))
            if t=="failure":
                raise ValueError("unavailable")
            return 4 if t=="old" else -2
        check = Verifier([model,model])
        active = {"a":"base", "b":"old"}
        self.assertEqual(check.check("What?", active, ["a"]).compare, "b")
        self.assertIsNone(check.check("What?", active, ["b"]).compare)
        self.assertEqual(len(calls), 4)
        active["b"] = "new"
        self.assertIsNone(check.check("What?", active, ["a"]).compare)
        self.assertEqual(len(calls), 8)
        del active["b"]
        self.assertEqual(check.check("What?", active, ["a"]).visible, ("a",))
        check.scores("Other?",active)
        self.assertEqual(len(calls), 12)
        with self.assertRaises(ValueError):
            check.scores("What?", {**active,"b":"failure"})
        self.assertIsNone(check._last)
        with self.assertRaises(ValueError):
            check.scores("What?", {str(i):"x" for i in range(LIMIT+1)})
