import unittest

import assistance_review as reader
from tools import review_depth as depth


class ParagraphScopeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.weights = reader.load()

    def read(self, text):
        return reader.predict(text, self.weights)

    def test_ordinal_is_a_destination_not_a_second_lift(self):
        for unit in ("07", "B4", "170"):
            for action, floor in (("Take", "3rd"), ("Use", "2nd"), ("Please ride", "11th")):
                text = f"🚉\r\n {action} elevator #{unit} to {floor} floor."
                with self.subTest(text=text):
                    data = self.read(text)
                    self.assertEqual([unit], data["model"])
                    self.assertEqual(unit, text[slice(*data["evidence"][unit])])
                    self.assertFalse(data.get("status_limits"))

    def test_no_bare_ranges_questions_or_work_directions(self):
        for text in ("Use lift 9 to 11", "Use lift 9 to 3rd floor?", "Never take lift 9 to 3rd floor",
                     "Employees only:\nUse lift 9 to 3rd floor", "Equipment delivery:\nTake lift 9 to 3rd floor",
                     "Staff only:\nTake elevator #9 to 3rd floor"):
            with self.subTest(text=text):
                self.assertFalse(self.read(text)["model"])

    def test_condition_does_not_assert_the_closure(self):
        text = "Guests may use lifts A1 and A2 if lift 13 is unavailable."
        data = self.read(text)
        self.assertEqual(["A1", "A2"], data["model"])
        self.assertFalse(data["affected"])
        self.assertTrue(data["condition_spans"])
        self.assertTrue(reader.compare(data, data["model"])["hold"])
        for alternative in ("A1 and A2", "71 & 73", "17, 18"):
            statement = text.replace("A1 and A2", alternative)
            self.assertFalse(self.read("No " + statement)["model"])
            self.assertFalse(self.read(statement.replace("may use", "may not use"))["model"])

    def test_contingent_asset_cannot_authorize_itself(self):
        data = self.read("Guests may use lifts 21 and 22 when lift 22 is closed.")
        self.assertFalse(data["model"])

    def test_capacity_is_not_equipment_or_a_new_audience(self):
        text = "물품 반입구\n카트 이용 가능\n최대 800kg\n승강기 19호기 탑승"
        data = self.read(text)
        self.assertFalse(data["model"])
        self.assertEqual(["19"], [row["id"] for row in data["goods"]])
        self.assertEqual("19", text[slice(*data["goods"][0]["span"])])
        for gap in ("\n", "Passengers:\n", "Opening times\n"):
            row = self.read("Goods access:\nCapacity 600 kg\n" + gap + "Take lift 04.")
            self.assertEqual(["04"], row["model"])
            self.assertFalse(row["goods"])

    def test_unbound_entries_never_create_assignments(self):
        text = "From the west gate, take lift 8. From the east gate, take lift 9."
        data = self.read(text)
        self.assertFalse(data.get("approaches"))
        self.assertEqual(["8", "9"], data["model"])
        self.assertTrue(reader.compare(data, ["8", "9"])["hold"])
        self.assertTrue(all(not r["ids"] for r in data["qualified"]))

    def test_driving_heading_cannot_cross_blank_line(self):
        text = "By road\nParking:\nPark under the building. Take lift 70."
        self.assertTrue(self.read(text)["condition_spans"])
        self.assertFalse(self.read(text.replace("Parking:", "\n"))["condition_spans"])


class ReviewDepthTest(unittest.TestCase):
    def test_equal_budgets_even_on_disagreement(self):
        order = list("abcdefghijkl")
        for size in (2, 3, 4):
            shift = size - 2
            choices = depth.choices(order, order[shift:] + order[:shift])
            self.assertEqual(size, len(choices["combined"]))
            self.assertEqual(len(choices["matched"]), len(choices["combined"]))
            self.assertEqual(order[:2], choices["combined"][:2])
            self.assertEqual(order, choices["all"])
        self.assertEqual(["a", "b", "l", "k"], depth.choices(order, order[::-1])["combined"])

    def test_reject_cross_station_and_duplicate_answers(self):
        order = list("abcdefghijkl")
        for bad in (order[:-1], order[:-1] + ["a"], order[:-1] + ["X"]):
            with self.assertRaises(ValueError):
                depth.choices(order, bad)
        with self.assertRaises(ValueError):
            depth.assess(["a", "b"], ["a", "a"])

    def test_partial_and_absent_are_not_complete(self):
        rows = [dict(choices={"raw": ["a", "b"]}, expected=t)
                for t in (["a"], ["b", "x"], ["y"], [])]
        self.assertEqual(depth.summarize(rows, "raw"), dict(
            lines=8, useful=2, extra=6, complete=1, partial=1, miss=1, absent=1, unsupported_lines=2))

    def test_saved_totals_conserve_questions_and_lines(self):
        for split, total in (("test", 40), ("follow", 45)):
            report = depth.replay(split)
            for summary in report["summary"].values():
                self.assertEqual(total, sum(summary[k] for k in ("complete", "partial", "miss", "absent")))
                self.assertEqual(summary["lines"], summary["useful"] + summary["extra"])
            self.assertEqual(report["summary"]["matched"]["lines"], report["summary"]["combined"]["lines"])
