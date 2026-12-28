import unittest

from tools.read_outage import read
from language import canonical


class StructuredTest(unittest.TestCase):
    def check(self, text, expected):
        result = read(text, "structured")
        self.assertEqual(result["recommended_ids"], expected)
        for key, spans in result["source_spans"].items():
            for a, b in spans:
                self.assertEqual(canonical(text[a:b]), key)

    def test_header_does_not_consume_first_building_number(self):
        self.check("Location\tEstimated return\tAlternative lifts\n2 Elev 2\tNext week\t2 Elev 7,9", ["7", "9"])

    def test_column_context(self):
        self.check("Lift ID | Time | Alternate access\nLift 1 | Friday | Lift 5", ["5"])

    def test_different_name_formats(self):
        self.check("Take lifts H3-G2 and H3-G5.", ["H3G2", "H3G5"])
        self.check("Use Elevator No. 02 or No. 07.", ["02", "07"])
        self.check("Use the R2 and R5 lifts.", ["R2", "R5"])
        self.check("Lifts one, two or three can be used.", ["ONE", "THREE", "TWO"])

    def test_no_equipment(self):
        self.check("Use the lifts one at a time.", [])
        self.check("Take the elevator one floor down.", [])
        self.check("Use the elevator on the second floor.", [])
        self.check("Use the lift at exit D.", [])

    def test_restrictions_and_locations(self):
        self.check("Use elevator C for staff only.", [])
        self.check("Use elevator 4 only after repairs.", [])
        self.check("Use the ramp near elevator 9.", [])
        self.check("Use lift A and the stairs near lift B.", ["A"])
