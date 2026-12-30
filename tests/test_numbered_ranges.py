import unicodedata
import unittest

import assistance_review as reader
import notice_demo
from tools import read_outage


class RangeTests(unittest.TestCase):
    def test_closed_interval_keeps_only_the_printed_endpoints(self):
        for start, end in (("２", "０８"), ("③", "⑪"), ("⑱", "㉘"), ("㉟", "㊿")):
            for sep in ("号機〜", "号機～", "～", "号機から"):
                label = start + sep + end + "号機"
                text = "🚇 エレベーター" + label + "は運転を停止します。"
                r = reader.predict(text, reader.load())
                with self.subTest(text=text):
                    ids = [unicodedata.normalize("NFKC", x) for x in (start, end)]
                    self.assertEqual([x["id"] for x in r["affected"]], ids)
                    self.assertEqual([text[slice(*x["span"])] for x in r["affected"]], [start, end])
                    self.assertFalse(r["model"])
                    interval, = r["lift_ranges"]
                    self.assertEqual(text[slice(*interval["span"])], label)
                    self.assertEqual(interval["endpoints"], ids)
                    self.assertTrue(reader.compare(r, [ids[0]])["hold"])

    def test_interior_draft_requires_review_without_materialising_an_id(self):
        s = "本館エレベーター④号機～⑫号機は停止します。"
        r = notice_demo.inspect(s, lift_ids="7")
        self.assertEqual(r["copied"]["inside_range"], ["7"])
        self.assertTrue(r["copied"]["hold"])
        self.assertNotIn("7", r["affected"])
        self.assertEqual(notice_demo.inspect(s, lift_ids="14")["copied"]["inside_range"], [])
        self.assertEqual(notice_demo.inspect(s, draft="Use lift 7.")["prose"]["status"], "hold")
        both = s + "７号機をご利用ください。"
        self.assertEqual(notice_demo.inspect(both)["range_conflicts"], ["7"])
        self.assertEqual(read_outage.read(both, "copy")["range_conflicts"], ["7"])

    def test_direction_preserves_range_as_a_group(self):
        s = "エレベーター1号機〜4号機をご利用ください。"
        r = reader.predict(s, reader.load())
        self.assertFalse(r["model"] or r["affected"])
        self.assertEqual(r["lift_ranges"][0]["role"], "use")
        self.assertTrue(reader.compare(r, [])["hold"])

    def test_circled_roles_preserve_original_offsets(self):
        text = "🚉 エレベーター⑪号機は停止中です。⑱号機をご利用ください。"
        r = notice_demo.inspect(text)
        self.assertEqual(r["suggested"], ["18"])
        self.assertEqual(r["affected"], ["11"])
        self.assertEqual([text[slice(*v["span"])] for v in r["marks"]], ["⑪", "⑱"])
        data = notice_demo.inspect("エレベーターは一部のみ運転します。\n（西側⑥号機、東側㉜号機）")
        self.assertFalse(data["affected"] or data["suggested"])
        self.assertEqual([v["id"] for v in data["availability"]], ["6", "32"])

    def test_exclude_non_lifts_bullets_ranges_and_retractions(self):
        for line in ("エレベーターは３階～５階に止まりません。", "発電機②号機～⑧号機は運転停止です。",
                     "エレベーター③号機～⑩号機は停止しません。", "エレベーター⑩号機は停止を解除しました。",
                     "エレベーターの改修工事は６月〜７月。", "エレベーターの運転時間は8時～12時です。",
                     "エレベーター３号機〜９号機の工事を中止します。", "貨物用エレベーター①号機〜③号機は停止中です。",
                     "エレベーターは利用可能。エスカレーター④号機～⑥号機が停止します。",
                     "エレベーター⑩号機を使用しないでください。"):
            with self.subTest(text=line):
                d = notice_demo.inspect(line)
                self.assertFalse(d["lift_ranges"] or d["affected"] or d["suggested"])
        r = notice_demo.inspect("エレベーター点検\n①１１号機は停止中です。")
        self.assertEqual(r["affected"], ["11"])


class IndirectTests(unittest.TestCase):
    def test_linked_requests_and_routes(self):
        for s in ("Rullestolbrukere benytter inngang 6.", "Rullestolbrukarar nyttar hovudinngangen.",
                  "Det er ingen terskler, men rullestolbrukere må bruke utgang 2.",
                  "Rullestolbrukere må kunne gå fra inngangen til setet.",
                  "🚢 Vi kan ikke garantere plass til elektriske rullestoler.",
                  "Vi har tre rullestolplasser. For å benytte disse må vi få beskjed på forhånd.",
                  "Det er egne rullestolplasser. Inngangen på østsiden må benyttes.",
                  "Det er ikkje heis, men rullestolbrukarar kan følgje vegen til inngangen."):
            with self.subTest(text=s):
                d = reader.predict(s, reader.load())
                self.assertTrue(d["condition_spans"] and reader.compare(d, [])["hold"])
                self.assertFalse(d["model"])
                for hint in d.get("advice", []):
                    self.assertTrue(all(s[slice(*hint[k])].strip() for k in ("action", "audience")))

    def test_no_new_holds_for_inventory_negation_and_other_audiences(self):
        for s in ("Vi har tre rullestolplasser.", "Rullestolbrukere trenger ikke bruke inngang 4.",
                  "De ansatte som frakter rullestoler benytter inngang 4.",
                  "Vi har rullestolplasser.\n\nTa kontakt før bestilling.",
                  "Vi har rullestolplasser. Mat er tilgjengelig. Ta kontakt ved bestilling.",
                  "Det finnes rullestoler. Andre besøkende bruker inngang 5.",
                  "Vi anbefaler rullestolbrukere å ta kontakt om mat før avreise.",
                  "Rullestolbrukere kan bruke heisen.", "Rullestol er tilgjengelig for utlån.",
                  "Bruker rullestolbrukere inngang 2?", "Rullestolbrukere kan velge mellom inngang 2 og 3."):
            with self.subTest(text=s):
                old = reader.predict_sections(s, reader.load())
                self.assertEqual(old["condition_spans"], reader.predict(s, reader.load())["condition_spans"])
