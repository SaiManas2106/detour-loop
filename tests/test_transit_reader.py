from unittest import TestCase

from tools.read_outage import read


class TransitTest(TestCase):
    def check(self, text, expected):
        result = read(text, "transit")
        self.assertEqual(result["recommended_ids"], sorted(expected))
        for key in expected:
            self.assertTrue(any(text[a:b] == result["source_forms"][key]
                                for a, b in result["source_spans"][key]))
        self.assertFalse(result["failed"])

    def test_grouped_alternatives(self):
        self.check("L’ascenseur n°21 est en panne. Empruntez les ascenseurs A et C.", ["A", "C"])

    def test_disrupted_and_recommended(self):
        self.check("Ascenseur 54 hors service, veuillez utiliser l’ascenseur n° 06.", ["06"])
        self.check("Prendre l'ascenseur 19 à la place de l'ascenseur 21.", ["19"])
        self.check("Bitte benutzen Sie den Aufzug Nr. AB 09.", ["AB09"])
        self.check("3號電梯維修，請改搭2號電梯。", ["2"])

    def test_unrelated_numbers(self):
        self.check("Bitte den Aufzug A4 nicht benutzen.", [])
        self.check("Veuillez utiliser l’ascenseur à la sortie 32.", [])
        self.check("Elevator 08 is closed. Use exit #4.", [])
        self.check("Take bus #8.", [])
        self.check("請勿使用2號電梯", [])

    def test_omitted_english_noun(self):
        self.check("Elevator 7 is closed. Please use #08 instead.", ["08"])

    def test_positions(self):
        result = read("⚠️ Bitte benutzen Sie den Aufzug (Nr. AB 09).", "transit")
        self.assertEqual(result["source_forms"]["AB09"], "AB 09")

    def test_previous_layout(self):
        self.check("Consider other options.\nLeg\tFacilities\nStreet\tLift AB 56 Closed Or Lift JJ 013 Working",
                   ["JJ013"])
