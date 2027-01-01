import json
import unittest

from tools.review_parts import review, example
from tools.form_practice import CASES


class FormReviewTests(unittest.TestCase):
    def test_existing_choices_and_metadata_remain_unchanged(self):
        for name in ("N31", "N49"):
            q, lines, selected, stored = example(name)
            for withdrawn in lines:
                calls = []

                def read(t, current):
                    calls.append(t)
                    return stored(t, current)

                old = review(q, lines, selected, stored, withdrawn, trace_parts=True)
                result = review(q, lines, selected, read, withdrawn, trace_parts=True, compare_form=True)
                self.assertEqual(len(calls), 3)
                for key in ("current", "after"):
                    comparison = result[key].pop("form")
                    self.assertTrue(comparison["manual_review_required"])
                    self.assertEqual(len(comparison["parts"]), 2)
                    if key == "after":
                        for row in [comparison["whole"], *comparison["parts"]]:
                            for choice in row.values():
                                self.assertNotEqual(choice["suggestion"], withdrawn)
                    for text in [q, *lines.values()]:
                        self.assertNotIn(text, json.dumps(comparison, ensure_ascii=False))
                self.assertEqual(old, result)

    def test_withdrawal_cannot_keep_a_policy_match(self):
        question, _, passage, other, remaining = CASES[0]
        lines = dict(rule=passage, other=other, remaining=remaining)

        def low(text, current):
            return tuple(dict.fromkeys(current, x) for x in [(-3, -9), -6, -4, .5])

        result = review(question, lines, ["other"], low, "rule", compare_form=True)
        self.assertEqual(result["current"]["form"]["whole"]["candidate"]["suggestion"], "rule")
        self.assertIsNone(result["after"]["form"]["whole"]["candidate"]["suggestion"])
        self.assertNotIn("rule", result["current"]["cited_ids"])
        self.assertEqual(tuple(result["review"]["selected"]), ("other",))
