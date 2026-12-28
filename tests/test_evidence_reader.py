from unittest import TestCase

import evidence_reader as reader
from tools import role_stress


class RoleTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.weights = reader.load()

    def read(self, text):
        return reader.predict(text, self.weights)

    def test_numeric_identity_and_role_swaps(self):
        for family, text, expected in role_stress.cases():
            with self.subTest(family=family, text=text):
                self.assertEqual(self.read(text)["model"], expected)

    def test_unicode_span_is_original(self):
        text = "🚈 エレベーター⑯をご利用ください。"
        data = self.read(text)
        self.assertEqual(data["model"], ["16"])
        self.assertEqual(text[slice(*data["evidence"]["16"])], "⑯")

    def test_quantity_and_id_in_same_document(self):
        result = self.read("エレベーター（５基）点検。エレベーター５号機をご利用ください。")
        self.assertEqual(result["model"], ["5"])
        self.assertEqual(result["excluded"][0]["reason"], "quantity")

    def test_verbatim_location_match_keeps_ambiguity(self):
        text = "中央改札のエレベーターをご利用ください。\n中央改札エレベーター③\n東口エレベーター③\n中央改札エレベーター⑳"
        result = self.read(text)
        self.assertEqual(result["model"], [])
        self.assertEqual([x["id"] for x in result["map_leads"]], ["3","20"])
        for x in result["map_leads"]:
            self.assertEqual(x["location"], "中央改札")
            self.assertIn("中央改札の",text[slice(*x["direction_span"])])
            self.assertIn(text[slice(*x["span"])], "③⑳")

    def test_suffix_and_standalone_label_do_not_imply_a_match(self):
        for s in ("北東口のエレベーターをご利用ください。", "東口エレベーターを使わないでください。", ""):
            d = self.read(s+"\n東口エレベーター⑥")
            self.assertEqual(d["map_leads"], [])
            self.assertEqual(d["model"], [])

    def test_prohibition_does_not_spread_to_other_clause(self):
        data = self.read("エレベーター８号機を使わないでください。エレベーター９号機をご利用ください。")
        self.assertEqual([w["id"] for w in data["warnings"]], ["8"])
        self.assertEqual(data["model"], ["9"])

    def test_update_does_not_erase_original_wording(self):
        data = self.read("西口のエレベーターをご利用ください。\n６月に修繕が完了しました。")
        self.assertEqual(len(data["description_spans"]), 1)
        self.assertEqual(len(data["update_spans"]), 1)
