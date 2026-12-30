import unittest

from tools import second_look as review


class SecondLookTest(unittest.TestCase):
    def setUp(self):
        self.items = list(range(12))

    def test_reverse_order_stops_at_two(self):
        x = review.select(self.items, [1, 0, *range(2, 12)])
        self.assertEqual(x["pCheck"], [0, 1])
        self.assertEqual(x["wCheck"], [1, 0])

    def test_trigger_only_uses_membership_and_keeps_each_order(self):
        x = review.select(self.items, [0, 3, 9] + [n for n in self.items if n not in (0, 3, 9)])
        self.assertEqual(x["pCheck"], [0, 1, 2])
        self.assertEqual(x["wCheck"], [0, 3, 9])
        self.assertEqual(x["union"], [0, 1, 3])

    def test_cap_can_drop_a_line_from_a_disjoint_pair(self):
        x = review.select(self.items, self.items[::-1])
        self.assertEqual(len(x["union"]), 4)
        self.assertNotIn(10, x["pCheck"])
        self.assertIn(10, x["union"])

    def test_both_searches_can_agree_and_be_wrong(self):
        x = review.select(self.items, self.items)
        rows = [dict(id="disagreement", expected=[0, 2], choices=x),
                dict(id="unsupported", expected=[], choices=x)]
        result = review.measure(rows, "pCheck")
        self.assertEqual(result["after_check"], 24)
        self.assertEqual(result["unsupported_lines"], 2)
        self.assertEqual(result["lost_answers"], ["disagreement"])
        self.assertEqual(result["lost_lines"], [["disagreement", 2]])
        self.assertEqual(review.measure(rows, "p3")["after_check"], 15)

    def test_reject_foreign_duplicate_or_short_order(self):
        for bad in (self.items[:-1], [1]+self.items[1:], [None]+self.items[1:]):
            with self.assertRaises(ValueError):
                review.select(self.items, bad)
        with self.assertRaises(ValueError):
            review.measure([dict(id="bad", expected=[15], choices=review.select(self.items, self.items))], "p2")

    def test_saved_result_and_mirror(self):
        for split, result in review.build().items():
            totals = result["totals"]
            self.assertEqual(result["expanded"], {"test": 17, "follow": 22}[split])
            self.assertEqual(totals["pCheck"]["lines"], totals["wCheck"]["lines"])
            self.assertEqual(totals["union"]["lines"], totals["pCheck"]["lines"])
            for side, expected in (("p", (23, 258)), ("w", (22, 267))):
                row = totals[side+"Check"]
                self.assertEqual(row["lost_lines"], [])
                self.assertEqual(row["lost_answers"], [])
                self.assertEqual(totals[side+"3"]["lines"] - row["lines"], 23)
                self.assertEqual((row["complete"], row["after_check"]),
                                 expected if split == "test" else (27, 285))
