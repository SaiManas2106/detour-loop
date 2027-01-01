import json
import unittest

from tools.review_parts import example, review


class SufficiencyReviewTests(unittest.TestCase):
    def test_staff_escort_is_an_answer_but_closing_time_is_not_a_start_time(self):
        q, lines, sel, read = example("N16")
        seen = []

        def once(text, inputs):
            self.assertNotIn(text, seen)
            seen.append(text)
            return read(text, inputs)

        report = review(q, lines, sel, once, "forge06", sufficiency=True)
        for part in report["current"]["sufficiency"]["parts"]:
            self.assertEqual(part["candidate"]["line"], "forge06")
        left = report["after"]["sufficiency"]
        self.assertNotIn("forge06", json.dumps(left))
        self.assertEqual(left["parts"][1]["previous"]["status"], "abstain")
        self.assertEqual(left["parts"][1]["candidate"]["status"], "ask")
        self.assertEqual(left["whole"]["candidate"]["basis"], "all_below_floor")
        self.assertTrue(left["manual_review_required"])
        self.assertTrue(report["recheck"])

    def test_no_new_citations_or_private_text(self):
        for name in ("N16", "N54", "N01"):
            q, lines, sel, read = example(name)
            for withdrawn in lines:
                baseline = review(q, lines, sel, read, withdrawn, facts=True)
                candidate = review(q, lines, sel, read, withdrawn, facts=True, sufficiency=True)
                for k in ("current", "after"):
                    data = json.dumps(candidate[k].pop("sufficiency"))
                    self.assertFalse(any(t in data for t in (q, *lines.values())))
                self.assertEqual(baseline, candidate)
