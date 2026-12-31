"""Business comparison. No network, private archive or reader tuning."""
from unittest import TestCase

from tools import editor_value as audit


class ReplayTests(TestCase):
    def event(self, offset, lift, *, withdrawn=False, wording=1):
        t = audit.FIRST + offset
        return [t, t if withdrawn else None, None if withdrawn else t, None, lift, 1, wording]

    def replay(self, rows, targets):
        refs = []
        for key, series in rows.items():
            for t, closed, *_ in series:
                if closed is None:
                    refs.append([key, t, *targets.get((key, t - audit.FIRST), ([], []))])
        result = audit.replay(rows, refs)
        self.assertEqual(result[:2], audit.interval_check(rows, refs))
        return result

    def test_same_second_change_or_withdrawal_is_not_an_old_direction(self):
        for withdrawn in (False, True):
            rows = {"x": [self.event(1, "7"), self.event(2, "7", withdrawn=withdrawn)],
                    "y": [self.event(2, "8")]}
            match = (["8"], ["8"])
            self.assertEqual(self.replay(rows, {("x", 1): match, ("x", 2): match})[:2], ([], set()))

    def test_prior_version_never_returns_or_looks_ahead(self):
        rows = {"x": [self.event(i, "7") for i in (1, 2, 4)], "y": [self.event(3, "8")]}
        match = (["8"], ["8"])
        self.assertEqual(self.replay(rows, {("x", 1): match, ("x", 4): match})[:2], ([], set()))

    def test_deduplicate_and_count_first_publication_only(self):
        rows = {"x": [self.event(1, "7")],
                "y": [self.event(2, "8"), self.event(3, "8"), self.event(4, "8", withdrawn=True)]}
        events, plain, gone = self.replay(rows, {("x", 1): (["8", "8"], ["8"]),
                                                ("y", 2): (["7"], ["7"])})
        self.assertEqual(events, [(audit.FIRST+2, "x", "y", "7", "8", audit.FIRST+1, True)])
        self.assertEqual(plain, {("x", "y")})
        self.assertEqual(gone["x", "y"], audit.FIRST+4)

    def test_literal_comparison_can_diverge_in_both_directions(self):
        rows = {"x": [self.event(1, "7")], "y": [self.event(2, "8")], "z": [self.event(2, "9")]}
        events, plain, _ = self.replay(rows, {("x", 1): (["9"], ["8"])})
        self.assertEqual(plain, {("x", "y")})
        self.assertEqual([(a, b) for _, a, b, *_ in events], [("x", "z")])

    def test_literal_rule_includes_unrelated_numbers_and_uses_header_only_when_empty(self):
        row = dict(lift="11", header="Use 24", text="11. Platform 8. B14. 15C. Track 8.")
        self.assertEqual(audit.numbers(row), ["8"])
        self.assertEqual(audit.numbers(dict(row, text="   ")), ["24"])

    def test_reject_missing_duplicate_or_unsupported_inputs(self):
        r = self.event(1, "7")
        for refs in ([], [["x", r[0], [], []]] * 2):
            with self.assertRaisesRegex(ValueError, "readings"):
                audit.replay({"x": [r]}, refs)
        for field in (2, 3):
            changed = r.copy()
            changed[field] = r[0]+1
            with self.assertRaises(ValueError):
                self.replay({"x": [changed]}, {})

    def test_changed_text_on_a_withdrawal_still_needs_reading(self):
        rows = {"a": [self.event(1, "7"), self.event(2, "7", withdrawn=True, wording=2)],
                "b": [self.event(1, "8"), self.event(3, "8", withdrawn=True)]}
        stats = audit.work(rows, audit.FIRST, audit.STOP)
        self.assertEqual((stats["baseline"], stats["reads"], stats["timing"]), (3, 3, 1))

    def test_published_comparison_and_example(self):
        r = audit.build()
        cases = audit.REPORT.read_text(encoding="utf-8")
        f = audit.verify_report(r, cases)
        self.assertEqual((f["pairs"], f["older"], f["newer"], f["single"]), (34, 26, 32, 13))
        self.assertEqual((f["total"]["repeat"], f["recent"]["repeat"]), (6785, 4))
        self.assertEqual((f["days"], f["span"], f["peak"]), (25, 88, 3))
        self.assertEqual([x[1:] for x in r["practice"]], [(0, "unchanged", []),
                                                          (1, "review", ["853"]), (0, "review", ["853"])])
        for bad in ("34 links", "25 of 88 UTC days", "630 reading prompts", "1039213 | 854", "12,759 | 6,785"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                audit.verify_report(r, cases.replace(bad, "wrong"))
        with self.assertRaisesRegex(ValueError, "literal"):
            audit.facts(dict(r, only_reader={("x", "y")}))
