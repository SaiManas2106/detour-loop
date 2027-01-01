import json
import unittest

from tools.review_parts import EXAMPLES, example, review
from tools.review_question import decision


class OfflineParts(unittest.TestCase):
    def test_examples_and_withdrawals(self):
        for name in EXAMPLES:
            q, lines, selected, read = example(name)
            old = decision(q, lines, selected, read(q, lines)[0], coverage=True)
            for withdrawn in lines:
                with self.subTest(case=name, removed=withdrawn):
                    result = review(q, lines, selected, read, withdrawn)
                    self.assertEqual(result["status"], "compared")
                    self.assertEqual(result["review"], old)
                    self.assertNotIn(withdrawn, result["after"]["cited_ids"])
                    self.assertTrue(all(x["id"] != withdrawn for x in result["prior_references"]))
                    self.assertTrue(result["after"]["manual_review_required"])
                    self.assertEqual(len(result["current"]["parts"]), 2)
                    for text in (q, *lines.values()):
                        self.assertNotIn(text, json.dumps(result, ensure_ascii=False))

    def test_keep_prior_citation_but_never_fill_missing_answer(self):
        result = review(*example("N31"), withdraw="orchard04")
        self.assertEqual(result["current"]["cited_ids"], ["orchard04", "orchard05"])
        self.assertEqual(result["recheck"], [1])
        self.assertEqual(result["prior_references"], [{"part": 2, "id": "orchard05"}])
        self.assertIn(1, result["after"]["unresolved"])

    def test_unknown_id(self):
        with self.assertRaises(ValueError):
            review(*example("N49"), withdraw="x")

    def test_failure_retains_selected_lines(self):
        q, lines, selected, read = example("N49")
        def broken(text, current):
            if text == q:
                return read(text, current)
            raise ValueError("No second part")
        got = review(q, lines, selected, broken)
        self.assertEqual(got["status"], "unavailable")
        self.assertTrue(got["manual_review_required"])
        self.assertNotIn("current", got)
        self.assertEqual(list(got["review"]["selected"]), selected)
