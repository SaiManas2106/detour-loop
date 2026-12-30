import unittest

import assistance_review as reader
import lift_reflow as flow
from tools import lamp_audit


class TextLayoutTests(unittest.TestCase):
    def test_offsets_across_line_endings(self):
        for sep in ("\n", "\r\n"):
            t = f"Please leave the train and take{sep}the lift #84 to the lobby."
            self.assertEqual(len(t), len(flow.unwrap(t)))
            self.assertNotIn("\n", flow.unwrap(t))
            result = reader.predict(t, reader.load())
            self.assertEqual(["84"], result["model"])
            self.assertEqual("84", t[slice(*result["evidence"]["84"])])

    def test_rows_and_sections_are_preserved(self):
        for left, right in (
            ("Passenger entrance 2 | Take", "the elevator on the right"),
            ("Elevator 24 (main entrance)", "Elevator 25 (south lobby)"),
            ("Contractors may only use the", "elevator by the ticket gate"),
            ("The lift by the exit is closed", "Use the lift at exit 2."),
            ("Proceed to the concourse and", "• Use lift #07"),
            ("Proceed to the concourse and", "\nuse the other elevator."),
            ("Passengers on the upper floor:", "take the lift to level 2"),
            ("A list of alternatives for visitors", "Staff only"),
            ("Affected equipment: Lift 45", "Detour: Use lift 45."),
        ):
            with self.subTest(left=left):
                s = left+"\n"+right
                self.assertEqual(s, flow.unwrap(s))

    def test_lower_bound_is_an_illustration_only(self):
        self.assertIsNone(lamp_audit.exact_lower(0, 0))
        self.assertEqual(0, lamp_audit.exact_lower(0, 3))
        self.assertAlmostEqual(0.05**(1/124), lamp_audit.exact_lower(124, 124))
        self.assertLess(lamp_audit.exact_lower(58, 58), 0.95)
        self.assertGreater(lamp_audit.exact_lower(59, 59), 0.95)
