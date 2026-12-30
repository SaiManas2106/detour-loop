import unittest
import unicodedata

import assistance_review as reader
import notice_demo
from tools import read_outage


class WorksTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.weights = reader.load()

    def parse(self, text):
        return reader.predict(text, self.weights)

    def test_group_spaces_and_offsets(self):
        for text, expected, warning in (
            ("🚉エレベーター（０９ 号機）は運転休止です。\n ５号機、８号機をご利用ください。", ["5", "8"], ["09"]),
            ("エレベーター７・８号機を停止し、３・４号機をご使用ください。", ["3", "4"], ["7", "8"]),
            ("エレベーター（Ｃ５号機）を休止します。Ｂ０２号機へ迂回してください。", ["B02"], ["C5"]),
            ("駅のエレベーター（6号機）改修工事を実施します。期間中は（2号機）をご利用いただくこととなります。",
             ["2"], ["6"]),
        ):
            with self.subTest(text=text):
                p = self.parse(text)
                self.assertEqual(p["model"], expected)
                self.assertEqual(sorted({i["id"] for i in p["affected"]}), warning)
                self.assertEqual(sorted(reader.compare(p, warning)["affected"]), warning)
                out = read_outage.read(text, "copy")
                self.assertEqual(out["recommended_ids"], expected)
                self.assertEqual(notice_demo.inspect(text)["affected"], warning)
                for k, span in list(out["recommendation_spans"].items()) + [(v["id"], v["span"]) for v in out["affected"]]:
                    self.assertEqual(unicodedata.normalize("NFKC", text[slice(*span)]).upper(), k)

    def test_separate_availability_and_floor_restriction(self):
        text = "エレベーター（５号機）は休止中。７号機は利用できますが、３階には停止しません。"
        p = self.parse(text)
        self.assertEqual(p["model"], [])
        self.assertEqual({i["id"] for i in p["affected"]}, {"5"})
        self.assertEqual([i["id"] for i in p["availability"]], ["7"])
        self.assertTrue(reader.compare(p, ["7"])["hold"])
        self.assertTrue(p["condition_spans"])

    def test_printed_range_no_longer_abstains_on_explicit_endpoints(self):
        text = "エレベーター1号機から3号機は運転休止です。"
        self.assertEqual(reader.predict_sections(text, self.weights)["affected"], [])
        result = self.parse(text)
        self.assertEqual([x["id"] for x in result["affected"]], ["1", "3"])
        self.assertEqual(result["model"], [])
        self.assertEqual(reader.compare(result, ["2"])["inside_range"], ["2"])

    def test_false_equipment_and_retracted_suspensions(self):
        for text in (
            "エレベーター案内：出口５、３号線、３番のりば、３階、東口。",
            "エレベーター２号機が停止の場合は、４号機をご利用ください。",
            "エレベーター2号機は運転停止を予定しておりましたが、中止となりました。",
            "エレベーター５号機は停止しません。",
            "エレベーター２号機の工事が完了しました。現在は運転中です。",
            "エレベーター４号機は２階のみ通過します。",
            "エレベーターは通常運転です。エスカレーター３号機は停止中です。",
            "エレベーター案内。発電機1号機は停止します。",
            "エレベーター６号機更新工事の説明会について。"):
            with self.subTest(text=text):
                self.assertEqual(self.parse(text)["affected"], [])

    def test_do_not_suggest_restricted_occurrences(self):
        for text in ("荷物専用エレベーター（８号機･９号機）をご使用ください。",
                     "搬入出用のエレベーターはありますか。\n東エレベーター７号機または事務所奥のエレベーター５号機をご利用ください。",
                     "エレベーターのご案内。職員専用の７号機をご利用ください。",
                     "エレベーター3号機を使用しないでください。",
                     "エレベーター１号機は使用可能です。"):
            with self.subTest(text=text):
                self.assertEqual(self.parse(text)["model"], [])

    def test_select_the_public_occurrence_of_a_shared_id(self):
        text = ("エレベーター停止期間\n№４号機作業時、厨房の運搬は№８号機を利用する。\n"
                "№５号機作業時、駐車場利用者の移動は、№８号機を利用する。")
        p = self.parse(text)
        self.assertEqual(p["model"], ["8"])
        self.assertEqual(p["evidence"]["8"][0], text.rindex("８"))
        self.assertEqual({i["id"] for i in p["affected"]}, {"4", "5"})

    def test_dated_rotation_keeps_directions(self):
        text = ("エレベーター停止期間\n①０３号機　６月１日～８日\n②１１号機　６月９日～１５日\n\n"
                "迂回方法\n①０３号機　エレベーター１１号機に迂回\n②１１号機　エレベーター０３号機に迂回")
        p = self.parse(text)
        self.assertEqual([(w["closed"], w["use"], text[slice(*w["date_spans"][0])])
                          for w in p["work_windows"]], [("03", "11", "６月１日～８日"), ("11", "03", "６月９日～１５日")])
        self.assertTrue(reader.compare(p, ["03", "11"])["hold"])
        self.assertEqual({i["id"] for i in p["affected"]}, {"03", "11"})

    def test_changing_only_lift_numbers_changes_only_those_roles(self):
        for unavailable, alternate in (("9", "2"), ("2", "9"), ("03", "3"), ("07", "A8"), ("A8", "07")):
            for gap in ("", " ", "　"):
                for sep in ("。", "。\n", "、"):
                    text = (f"🚇 エレベーター（{unavailable}{gap}号機）は運転休止です{sep}"
                            f"エレベーター（{alternate}{gap}号機）をご利用ください。")
                    with self.subTest(text=text):
                        p = self.parse(text)
                        self.assertEqual(p["model"], [alternate])
                        self.assertEqual({i["id"] for i in p["affected"]}, {unavailable})
                        self.assertFalse(p["conflicts"])


class IndirectNorwegianTest(unittest.TestCase):
    def test_access_and_action_can_reverse(self):
        for text, target in (
            ("🚇 Ta bussen hvis du trenger heis.", "Ta bussen"),
            ("Bruk den nedre inngangen dersom du har rullestol.", "Bruk den nedre inngangen"),
            ("Med rullestol kan du benytte deg av den andre døren.", "kan du benytte deg av den andre døren"),
            ("Reisande i rullestol kan enkelt ta seg inn på perrongen.", "kan enkelt ta seg inn"),
            ("Vi ber deg som bruker rullestol om å møte opp før avreise.", "møte opp"),
            ("Hvis du bruker rullestol, må du fylle ut skjemaet.", "fylle ut skjemaet"),
        ):
            with self.subTest(text=text):
                item = notice_demo.inspect(text)
                self.assertTrue(item["conditions"])
                self.assertTrue(any(text[slice(*r["action"])] == target for r in item["advice"]))
                self.assertFalse(item["passenger_cue"] or item["suggested"])
                self.assertEqual(item["advice"], read_outage.read(text, "copy")["advice"])

    def test_keep_manual_prompt_on_limitation_or_uncertainty(self):
        for text in ("Bussene er utstyrt med rampe for rullestol, men den er midlertidig stengt.",
                     "Bussen er tilrettelagt for rullestol kun på hverdager.",
                     "Er det tilrettelagt for rullestolbrukere?",
                     "Ta tog 4. Bussen har plass til rullestol.",
                     "Her er det tilrettelagt for rullestol. Vent ved plattformen."):
            with self.subTest(text=text):
                d = notice_demo.inspect(text)
                self.assertTrue(d["conditions"] or d["passenger_cue"])

    def test_do_not_quiet_ambiguous_needs_or_hints_in_other_languages(self):
        for s in ("Rullestol i bilen.", "Wheelchairs. Special assistance at the desk."):
            self.assertTrue(notice_demo.inspect(s)["passenger_cue"])
        for s in ("Hallen er tilrettelagt for rullestolbrukere.",
                  "Bussene er utstyrt med rullestolrampe for enkel ombordstigning for personer med redusert mobilitet."):
            result = notice_demo.inspect(s)
            self.assertFalse(result["passenger_cue"] or result["conditions"])

    def test_no_instruction_across_subjects_sentences_or_rejections(self):
        for text in ("Velg inngang for teknikere med rullestol.",
                     "Bruk ikke denne døren hvis du bruker rullestol.",
                     "Ta heisen. Rullestoler kan lånes.",
                     "Reisende i rullestol kan kjøpe billetter til neste fly.",
                     "Ta bussen om morgenen. Tilrettelagt for rullestol."):
            with self.subTest(text=text):
                self.assertFalse(notice_demo.inspect(text)["advice"])
