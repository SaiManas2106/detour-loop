import itertools
import unittest

from tools import location_review as review


class LocationExercise(unittest.TestCase):
    def test_equal_per_method_and_article_has_no_answers(self):
        rows = review.items()
        self.assertEqual(len(review.PAIRS), 6)
        for start in range(2):
            self.assertCountEqual([row[-1] for row in review.PAIRS[start::2]], "CMS")
        for a, b in rows:
            self.assertNotEqual(a["text"], b["text"])
            self.assertTrue(a["spans"])
            for item in (a, b):
                for i, j in item["spans"]:
                    self.assertTrue(0 <= i < j <= len(item["text"]))
        html = review.page()
        self.assertNotIn("__ITEMS__", html)
        self.assertNotIn("DL1-", html)
        self.assertNotIn("".join(row[-1] for row in review.PAIRS), html)
        self.assertIn("connect-src 'none'", html)
        for token in ("localStorage", "sessionStorage", "fetch(", "https://", "http://"):
            self.assertNotIn(token, html)

    def test_every_answer_pattern_and_both_orders(self):
        for arm in "AB":
            for choices in itertools.product("CMSU", repeat=6):
                answers = "".join(choices)
                result = review.score(f"LP1-{arm}-{answers}-{review.digit(arm, answers)}")
                for group in result.values():
                    self.assertEqual(3, group["decisions"])
                    self.assertEqual(3, sum(v for k, v in group.items() if k != "decisions"))
                self.assertEqual(answers.count("U"), sum(group["unsure"] for group in result.values()))

    def test_backwards_assignment_and_missing_codes(self):
        key = "".join(row[-1] for row in review.PAIRS)
        for arm in "AB":
            for sample, kind, expected in ((key, "exact", 3), ("S"*6, "missed_problem", 2),
                                           ("U"*6, "unsure", 3), ("C"*6, "extra_correction", 1)):
                code = f"LP1-{arm}-{sample}-{review.digit(arm, sample)}"
                counts = review.score(code)
                self.assertEqual([expected, expected], [r[kind] for r in counts.values()])
                for bad in (code[:-1], code+"x", code.replace("LP1", "XX"), code[:-1]+str((int(code[-1])+1)%10)):
                    with self.assertRaises(ValueError):
                        review.score(bad)
        sample = "U" + key[1:]
        first, second = [review.score(f"LP1-{arm}-{sample}-{review.digit(arm, sample)}") for arm in "AB"]
        self.assertEqual(1, first["highlight"]["unsure"])
        self.assertEqual(first["highlight"], second["plain"])

    def test_one_order_cannot_compare_individual_items(self):
        for arm in "AB":
            choices = "U" * 6
            sample = f"LP1-{arm}-{choices}-{review.digit(arm, choices)}"
            group = review.panel(iter([sample]))
            self.assertFalse(group["both_orders"] or group["balanced"])
            self.assertIsNone(group["pairs"])
            self.assertEqual(1, group["paired"]["tied"])
            self.assertEqual(3, group["decisions"]["plain"]["unsure"])
            self.assertNotIn(sample, str(group))

    def test_panel_respects_pairing_and_item_assignment(self):
        key = "".join(row[-1] for row in review.PAIRS)
        # One missed change in the first position, reversed by order.
        choices = "S" + key[1:]
        samples = [f"LP1-{arm}-{choices}-{review.digit(arm, choices)}" for arm in "AB"]
        group = review.panel(samples)
        self.assertTrue(group["both_orders"] and group["balanced"])
        self.assertEqual(2, group["people"])
        self.assertEqual(dict(better=1, tied=0, worse=1, sum_exact_change=0, sum_missed_change=0),
                         group["paired"])
        for display in ("plain", "highlight"):
            self.assertEqual([0, 1, 1, 1, 1, 1], [row[display]["exact"] for row in group["pairs"]])
            self.assertEqual(1, group["decisions"][display]["missed_problem"])
        # Codes contain decisions only. Different people can give identical answers.
        group = review.panel(samples + [samples[0]])
        self.assertTrue(group["both_orders"])
        self.assertFalse(group["balanced"])
        self.assertEqual(1, group["paired"]["sum_missed_change"])
        self.assertEqual(-1, group["paired"]["sum_exact_change"])
        self.assertNotIn("LP1", str(group))

    def test_panel_rejects_empty_or_incomplete_series(self):
        for invalid in ([], ["LP1"], ["LP1-A-SSSSSS-" + str(review.digit("A", "SSSSSS")), "mistyped"]):
            with self.assertRaises(ValueError):
                review.panel(invalid)
