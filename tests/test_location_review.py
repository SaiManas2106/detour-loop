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
