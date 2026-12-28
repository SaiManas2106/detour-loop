from unittest import TestCase

from language import RX
from outage_tokens import EXPANDED
from outage_reader import contexts
from lift_classifier import events


class ExtendedTokenTests(TestCase):
    def assert_tokens(self, text, expected):
        for code, (i, j), _ in events(text, EXPANDED):
            self.assertIn(code, expected)
            self.assertEqual(text[i:j], expected[code])
        self.assertEqual(set(contexts(text, EXPANDED)), set(expected))

    def test_letters_lists_and_quotes(self):
        self.assert_tokens("Use elevators ZXA14 & ZXB15.", {"ZXA14": "ZXA14", "ZXB15": "ZXB15"})
        self.assert_tokens("Lift ‘M’ is out. Take Lift 'T'.", {"M": "M", "T": "T"})
        self.assert_tokens('Use lifts "4" or "07".', {"4": "4", "07": "07"})
        self.assert_tokens("Lifts Nos. AB-20 and CDE22B.", {"AB20": "AB-20", "CDE22B": "CDE22B"})
        self.assert_tokens("Elevator (AB17) suspended.", {"AB17": "AB17"})

    def test_no_semantic_or_production_changes(self):
        self.assert_tokens("Take the elevator to level 5 at exit 09.", {})
        self.assert_tokens("Use lift 3-07.", {"3-07": "3-07"})
        self.assertEqual(contexts("Lift ZXA14 is closed."), {})
        self.assertEqual([k for k in RX if RX[k] != EXPANDED[k]], ["mention", "next"])
