import unittest

import assistance_review as reader
import notice_demo


class ScopeTests(unittest.TestCase):
    def read(self, text):
        return reader.predict(text, reader.load())

    def test_group_before_noun_and_access_by_floor(self):
        for labels in ("⑨〜⑮", "０９～１５", "9号機から15"):
            source = ("🚇 エスカレーターを降り、上層階行きの" + labels
                      + "号機エレベーターをご利用ください。⑩～⑫号機は地下3階からの利用も可能です。")
            data = self.read(source)
            self.assertFalse(data["model"] or data["affected"])
            self.assertTrue(data["condition_spans"])
            self.assertEqual([x["role"] for x in data["lift_ranges"]], ["use", "available"])
            self.assertEqual([x["id"] for x in data["availability"]], ["10", "12"])
            self.assertEqual(source[slice(*data["lift_ranges"][0]["span"])], labels+"号機")
            self.assertTrue(reader.compare(data, ["12"])["hold"])

    def test_reassignment_and_explicit_restriction(self):
        s = "患者の方にはエレベーター④～⑬号機を使用いただくことになります。患者様はエレベーター⑮号機が使用できなくなりました。"
        data = self.read(s)
        self.assertEqual(data["lift_ranges"][0]["endpoints"], ["4", "13"])
        self.assertEqual([x["id"] for x in data["affected"]], ["15"])
        self.assertFalse(data["model"])
        self.assertTrue(data["condition_spans"])

    def test_short_unit_groups_exclude_floors_and_cancellations(self):
        for label in ("２号、７号", "②号及び⑦号", "②号・７号"):
            text = label+"エレベーター停止期間：１月２日から２月３日"
            self.assertEqual(set(notice_demo.inspect(text)["affected"]), {"2", "7"})
        for s in ("３階・９階エレベーター停止期間", "出口②号エレベーター停止期間",
                  "③号・④号エレベーター停止期間は未定です。", "⑩号昇降機の休止期間を取り消します。"):
            self.assertFalse(self.read(s)["affected"])

    def test_rotation_requires_explicit_stop_and_date(self):
        line = "乗用エレベーター（⑬号機） 令和9年（2027年）5月10日から"
        base = "エレベーターの更新工事を行います。1台ずつ停止します。\n更新工事日程\n"
        data = self.read(base+line)
        self.assertEqual([i["id"] for i in data["affected"]], ["13"])
        self.assertFalse(data["model"])
        for context in ("", base.replace("停止", "点検"), base+"工事は中止です。\n", base+"\n"):
            self.assertFalse(self.read(context+line)["affected"])
        self.assertFalse(self.read(base+line.split(" ")[0])["affected"])

    def test_freight_context_ends_before_a_passenger_instruction(self):
        prefix = "資材の搬出は専用の入口に限ります。"
        cargo = "エレベーターは⑦号機、⑧号機を使用してください。"
        data = self.read(prefix+cargo+"お客様はエレベーター⑨号機をご利用ください。")
        self.assertEqual({i["id"] for i in data["goods"]}, {"7", "8"})
        self.assertEqual(data["model"], ["9"])
        for boundary in ("\n\n", "作業後は退出します。", "来場者の方は"):
            self.assertFalse(self.read(prefix+boundary+cargo)["goods"])
        self.assertFalse(self.read(prefix+"エレベーター⑪〜⑭号機を使用してください。")["goods"])

    def test_barrier_and_instruction_need_to_be_adjacent(self):
        base = "工事で休止中はエレベーターを利用できません。"
        steps = "階段を利用してください。"
        self.assertTrue(self.read(base+steps)["condition_spans"])
        for gap in ("\n\n", "こちらは会議室です。"):
            self.assertFalse(self.read(base+gap+steps)["condition_spans"])

    def test_indirect_restrictions_and_obligations_have_literal_evidence(self):
        for s in ("Vi har ikkje høve til å ta med rullestolar på bussen.",
                  "Galleriet er utilgjengeleg for rullestolbrukarar.",
                  "Rullestolplasser må kjøpes separat.",
                  "Det er egne rullestolplasser. For disse plassene er du nødt til å ringe.",
                  "Rullestolbrukere må rundt huset og inn fra vest.",
                  "Du som sitter i rullestol, ring oss gjerne på forhånd.",
                  "På toget er det plass til rullestol, gi beskjed i resepsjonen.",
                  "Bussen er tilpasset for rullestol. Ta kontakt på forhånd."):
            with self.subTest(s=s):
                d = self.read(s)
                self.assertTrue(d["condition_spans"])
                self.assertTrue(reader.compare(d, [])["hold"])
                for hint in d.get("advice", []):
                    self.assertTrue(all(s[slice(*hint[k])].strip() for k in ("action", "audience")))

    def test_rejected_new_links(self):
        for s in ("Rullestolplasser må ikke kjøpes separat.",
                  "Rommet er ikke utilgjengelig for rullestolbrukere.",
                  "Rullestolbrukere er velkomne. Restauranten var utilgjengelig for syklister.",
                  "Vi har rullestolplasser. For disse plassene må personalet ringe.",
                  "Vi har rullestolplasser. Ta kontakt om prisen på forhånd.",
                  "Vi har rullestolplasser. For andre billetter må du ta kontakt.",
                  "Vi tilbyr sitteplasser for rullestolbrukere.\n\nTa kontakt på forhånd.",
                  "Har vi ikke mulighet til å ta med rullestol om bord?"):
            with self.subTest(s=s):
                old = reader.predict_ranges(s, reader.load())
                self.assertEqual(old["condition_spans"], self.read(s)["condition_spans"])
