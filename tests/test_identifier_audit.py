from unittest import TestCase

from tools.identifier_audit import change, TABLES
from notice_demo import inspect


class SwapTests(TestCase):
    def test_change_only_numeric_lift_references(self):
        for table in TABLES:
            text = "Use lift 23 at exit 23. Then take lift 23."
            changed, expected = change(text,["23"],table)
            self.assertEqual(changed, text.replace("lift 23","lift "+expected[0]))
            self.assertIn("exit 23",changed)

    def test_no_collisions_or_inferred_ranges(self):
        for table in TABLES:
            code = "34".translate(table)
            self.assertEqual(change("Use lift 34 near exit "+code,["34"],table), "number collision")
            self.assertEqual(change("Use lift 1–3.",["1–3"],table),"non-numeric target")
            self.assertEqual(change("Take bus 34.",["34"],table),"missing literal")

    def test_same_exit_keys_are_not_an_equipment_decision(self):
        d = inspect("Use lifts near exits 3 and 5.", "Use the lifts by exits 5 and 3.")
        self.assertEqual(d["comparison"]["status"],"same")
        self.assertFalse(d["suggested"])
        self.assertFalse(d["conflicts"])
