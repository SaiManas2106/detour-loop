from unittest import TestCase

from language import references


class NumberedLiftTests(TestCase):
    def check(self, text, expected):
        refs = list(references(text))
        self.assertEqual([r["to"] for r in refs], expected, text)
        self.assertEqual([text[r["offset"]:r["offset"] + r["length"]] for r in refs], expected)

    def test_explicit_parentheses(self):
        self.check("Take the elevator (012) to floor 7.", ["012"])
        self.check("Reach one of the lifts (8 or 12) near exit 3.", ["8", "12"])
        self.check("Use lifts (7, 9 and 11) to transfer.", ["7", "9", "11"])

    def test_counts_restrictions_and_inventories(self):
        for text in ("Take the lift (3) floors up.", "Use the lift (2) times.",
                     "Elevator (8) is closed.", "Do not use lifts (1 or 2).",
                     "Use lifts (5 or 7) after repairs are complete.",
                     "Elevator (9) | Destination | Lobby", "Lift No R 06 | Wing | -",
                     "Walk past elevator (4) and take the stairs.", "Take lift (3, 5 minutes)."):
            self.check(text, [])

    def test_following_boarding_instruction(self):
        self.check("You will see elevator number 30 on your left. Get on the elevator.", ["30"])
        self.check("You will see elevator number 30 on your left. Get on the elevator 9.", ["9"])
        self.check("You will see elevator number 30 on your left. Do not board.", [])
        self.check("There is lift 8, so please take that and go up.", ["8"])
        self.check("There is lift 8, so please take that bus.", [])
