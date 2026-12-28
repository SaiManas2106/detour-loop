from unittest import TestCase

from tools.read_outage import read


class BulletinTest(TestCase):
    def test_self_recommendation_is_recorded_and_flagged(self):
        text = "Panne : Ascenseur 006 à l'entrée\nItinéraire alternatif : utilisez l'ascenseur 006."
        result = read(text, "bulletin")
        self.assertEqual(result["recommended_ids"], ["006"])
        warning, = result["conflicts"]
        a, b = warning["affected_spans"][0]
        c, d = warning["recommendation_span"]
        self.assertEqual(text[a:b], "006")
        self.assertEqual(text[c:d], "006")
        self.assertLess(b, c)
        self.assertIn("Hold", result["review"])

    def test_two_assets(self):
        result = read("Affected equipment: Elevator 19 to the street\nPlease use Lift 06 instead.", "bulletin")
        self.assertEqual(result["recommended_ids"], ["06"])
        self.assertEqual(result["conflicts"], [])

    def test_disrupted_field_only(self):
        result = read("Équipement concerné : ascenseur 76 vers les quais\nMerci de contacter un agent.", "bulletin")
        self.assertFalse(result["recommended_ids"])
        self.assertFalse(result["conflicts"])

    def test_cjk_directions(self):
        result = read("無障礙通道改由7號電梯進出。", "bulletin")
        self.assertEqual(result["recommended_ids"], ["7"])
        self.assertEqual(read("暫停使用8號電梯進出。", "bulletin")["recommended_ids"], [])

    def test_ordinary_instructions(self):
        text = "Elevator 6 is out of service. Take elevator 8 to reach the concourse."
        self.assertEqual(read(text, "bulletin")["recommended_ids"], ["8"])
