"""Equipment names must not collide across schemes or create false edges."""
import unittest
from language import references, canonical
from tools.operator_check import extract, parity, RX


class OperatorTransferTests(unittest.TestCase):
    def test_numeric_segments_remain_distinct(self):
        self.assertEqual(canonical("07 - 14"), "07-14")
        self.assertNotEqual(canonical("07-14"), canonical("0714"))
        self.assertEqual(canonical("EL-14"), "EL14")
        self.assertEqual(canonical("G-9"), "G9")
        self.assertEqual(canonical("07A", "B"), "07A")
        self.assertEqual(canonical("07A", "EL01X"), "EL07A")

    def test_original_spans_and_browser_agree(self):
        cases = [
            ("Use elevator Z to reach the lobby.", ["Z"]),
            ("Lift 221, elevator 3A.", ["221"]),
            ("Use elevator 1A or 7B. Avoid gate 1A.", ["1A", "7B"]),
            ("Use elevator A to reach bus 3B.", ["A"]),
            ("Take lifts A or C.", ["A", "C"]),
            ("▶ Take lift 08 - 16, then lift 4-03.", ["08-16", "4-03"]),
            ("Ride lift J, but do not use lift X.", ["J"]),
            ("Elevator R: out of service. Take lift E.", ["E"]),
            ("Use elevator (x2) and change trains.", []),
            ("Use the lift a few metres ahead.", []),
            ("Use the lifts 1-3.", []),
            ("Lift Q is open.", []),
            ("Lift B will re-open soon. For now, take lift D.", ["D"]),
            ("Use elevator C. Disregard that instruction. Take lift 08.", ["08"]),
            ("Take lift C. This advice is no longer valid. Use elevator E.", ["E"]),
            ("Use lift D. Ignore that route number on the bus.", ["D"]),
            ("Use lift E. Take bus 14. Disregard that instruction.", ["E"]),
            ("Use lift 3 and take lift 6. Ignore that instruction.", ["3"]),
            ("Take lift X2 to continue.", ["X2"]),
            ("Take the lift 4-6 pm.", []),
            ("Take lift B or a bus.", ["B"]),
            ("Take lift Q to reach exit K.", ["Q"]),
        ]
        rows = []
        for text, expected in cases:
            with self.subTest(text=text):
                actual, spans = extract(text, RX)
                self.assertEqual(actual, expected)
                rows.append([text, spans])
        import shutil
        if shutil.which("node"):
            parity(rows)

    def test_no_truncated_source(self):
        text = "Ride elevator 1-25 and lift 12-5."
        self.assertEqual([text[r["offset"]:r["offset"]+r["length"]] for r in references(text)],
                         ["1-25", "12-5"])
