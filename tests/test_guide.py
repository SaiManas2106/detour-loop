import unittest

from guide import read_station


class GuideTests(unittest.TestCase):
    def test_strict_columns_and_ambiguous_names(self):
        rows = read_station("Gate No. 13\tLift No.3A\tOpposite lift 17\nLift 1-13\t-\tGate 3")
        self.assertEqual(rows["ids"], ["1-13", "3A"])
        self.assertEqual(rows["evidence"][0],
                         dict(row=1, column=2, code="3A", location="Opposite lift 17"))
        self.assertEqual(rows["unresolved"], [])

    def test_optional_location_cannot_introduce_a_lift(self):
        no_internal = read_station("Lift No.7\nNear Gate No.4")
        self.assertEqual(no_internal["ids"], ["7"])
        self.assertEqual(no_internal["unresolved"], [])
        self.assertEqual(read_station("Lift 7\nNear lift 9")["unresolved"], [1])
        table = read_station("Main Gate\nLift No.1,2&4 in concourse next to Gate 8\nNorth")
        self.assertEqual(table["ids"], ["1", "2", "4"])
        self.assertEqual(table["unresolved"], [])

    def test_gate_numbers_and_phone_numbers(self):
        text = "Gate No.1\nNot Required\nPhone 422\n\nGate No.2\n-\nNear gate 4"
        self.assertEqual(read_station(text.replace("\n", "\r\n"))["ids"], [])

    def test_fail_incomplete_and_duplicate_fields(self):
        self.assertEqual(read_station("Use lift 4.")["unresolved"], [1])
        self.assertEqual(read_station("Lift 4\t\tNear exit")["unresolved"], [1])
        self.assertEqual(read_station("Lift 4 is broken\t-\tNear exit")["unresolved"], [1])
        data = read_station("Lift No.4 & 4A\nLift No.4\nDoor")
        self.assertEqual(data["ids"], ["4", "4A"])
        self.assertEqual(len(data["evidence"]), 3)
        self.assertEqual(read_station("")["rows"], 0)
