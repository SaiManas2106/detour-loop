from unittest import TestCase

from tools.read_outage import read


class MapTest(TestCase):
    def test_group_and_onward_leg(self):
        text = "エレベーター（FまたはH,J）で下に降りて、エレベーター（R）で上がってください。"
        r = read(text, "map")
        self.assertEqual(r["recommended_ids"], ["F", "H", "J", "R"])
        self.assertEqual([x["ids"] for x in r["mention_groups"]], [["F", "H", "J"], ["R"]])
        for item in r["mention_groups"]:
            self.assertEqual(item["ids"], [text[a:b] for a, b in item["spans"]])

    def test_destination_punctuation(self):
        text = "エレベーター（T）で3階（東口、広場）に上がってください。"
        self.assertEqual(read(text, "map")["recommended_ids"], ["T"])

    def test_work_and_restriction(self):
        self.assertFalse(read("エレベーター（J・R）の点検工事を予定しています。", "map")["recommended_ids"])

    def test_duplicate_warning_remains_visible(self):
        text = "Équipement affecté : ascenseur 72\nSolution : prenez l’ascenseur 72."
        r = read(text, "map")
        self.assertEqual(r["recommended_ids"], ["72"])
        self.assertEqual([v["id"] for v in r["conflicts"]], ["72"])
