import json
import unittest

from tools.review_parts import example, review


class ReplacementViewTests(unittest.TestCase):
    def test_removed_line_is_history_only_and_not_active_evidence(self):
        for name in ("N16", "N54"):
            q, lines, sel, read = example(name)
            for k in lines:
                baseline = review(q, lines, sel, read, k)
                report = review(q, lines, sel, read, k, replacement=True)
                view = report["after"].pop("replacement")
                self.assertEqual(report, baseline)
                self.assertTrue(view["manual_review_required"])
                self.assertNotIn(k, json.dumps(view))
                self.assertTrue(all(t not in json.dumps(view) for t in (q, *lines.values())))

    def test_no_withdrawal_cannot_be_treated_as_a_replacement(self):
        with self.assertRaises(ValueError):
            review(*example("N16"), replacement=True)
