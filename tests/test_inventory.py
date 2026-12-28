from unittest import TestCase

from language import references


class InventoryTests(TestCase):
    def test_inventory_and_explicit_recommendations(self):
        for phrase in ("Lift 48, between the lobby and level 4.",
                       "Lift 48 between platforms 2 and 3.",
                       "Lift 48 Platform 2 - Status: In service"):
            self.assertEqual(list(references(phrase)), [])
            self.assertEqual([r["to"] for r in references(phrase, literal=True)], ["48"])
            for prefix in ("Recommended ", "Use ", "Go via ", "Alternate ", "Take "):
                self.assertEqual([r["to"] for r in references(prefix + phrase)], ["48"])

    def test_new_instruction_and_terse_sign(self):
        for text in ("Lift 9, between the street and lobby.\nTake lift 07 to board.",
                     "Lift 9 Platform 3 - Status: Closed. Take lift 07.",
                     "Lift 07", "Lift 07 for the lobby.", "Lift 07 to reach the concourse."):
            self.assertEqual([r["to"] for r in references(text)], ["07"])
