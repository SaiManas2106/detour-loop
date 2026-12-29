import unittest

import assistance_review as reader
import notice_demo
from tools import works_check


class LayoutTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.weights = reader.load()

    def parse(self, text):
        return reader.predict(text, self.weights)

    def test_explicit_header_layouts_and_literal_dates(self):
        for gap in ("\n", "\r\n", " | ", "（西側） | ", "："):
            for key in ("８", "３２", "０７"):
                with self.subTest(gap=gap, key=key):
                    s = "🛠 館内エレベーターの使用停止期間\n" + key + "号機" + gap + "令和9年4月15日～17日\n20号機\n5月4日"
                    v = self.parse(s)
                    self.assertEqual({i["id"] for i in v["affected"]}, {str(int(key)).zfill(len(key)), "20"})
                    for item in v["affected"]:
                        self.assertIn(s[slice(*item["span"])], (key, "20"))
                    self.assertFalse(v["model"])

    def test_titles_active_car_and_restricted_approach(self):
        for suffix in ("使用中止のお知らせ", "利用休止のお知らせ", "運転を休止します"):
            v = self.parse("南側エレベーター（１２号機）" + suffix)
            self.assertIn("12", {i["id"] for i in v["affected"]})
        v = self.parse("工事中のエレベーターは４号機のみの運転となります。")
        self.assertEqual([x["id"] for x in v["availability"]], ["4"])
        self.assertFalse(v["model"] or v["affected"])
        s = "地下からお越しの方\nエレベーター２号機をご使用ください。"
        v = self.parse(s)
        self.assertEqual(v["model"], ["2"])
        self.assertIn([0, len(s)], v["condition_spans"])

    def test_no_date_from_another_car_or_topic(self):
        for s in ("エレベーター点検計画\n３号機\n4月10日",
                  "エレベーターの停止日時\nエスカレーター点検\n３号機\n4月10日",
                  "エレベーター利用停止のお知らせ\n３号機\n\n4月10日",
                  "エレベーター利用停止のお知らせ\n３号機は利用可能\n4月10日",
                  "エレベーターの運転休止を解除しました。\n３号機\n4月10日",
                  "エレベーター３号機の工事中止のお知らせ",
                  "エレベーター運転休止のお知らせ\n３号機\n新年度の予定\n4月10日",
                  "エレベーター使用停止期間\n３号機\n運転再開日 4月10日",
                  "エレベーターの運転中止のお知らせ\n３号機を除く\n4月10日"):
            with self.subTest(s=s):
                self.assertFalse(self.parse(s)["affected"])
        v = self.parse("エレベーターの運転休止期間\n３号機\n８号機\n4月10日")
        self.assertEqual([item["id"] for item in v["affected"]], ["8"])

    def test_heading_and_indirect_request(self):
        for s, audience in (
            ("Reisende med rullestol\nVi ber dere om å oppgi behov for hjelp.", "rullestol"),
            ("For rullestolbrukere\nVennligst opplys om stolens vekt.", "rullestolbrukere"),
            ("Du bes oppgi om du bruker rullestol.", "rullestol"),
            ("For å reise med rullestol må du kunne gå om bord.", "rullestol"),
            ("Rullestolinngangen ligger på nordsiden.", "Rullestolinngangen")):
            with self.subTest(s=s):
                r = notice_demo.inspect(s)
                self.assertTrue(r["conditions"] and r["advice"])
                self.assertIn(audience, [s[slice(*a["audience"])] for a in r["advice"]])
                self.assertFalse(r["passenger_cue"] or r["suggested"])

    def test_unrelated_or_negated_requests(self):
        for s in ("Rullestolbrukere\n\nVi ber deg oppgi navnet ditt.",
                  "Rullestolbrukere\nVi ber dere oppgi refusjon.",
                  "Rullestolbrukere bes ikke oppgi vekt.",
                  "Det finnes rullestol. Vi ber deg oppgi antall.",
                  "Rullestolbrukere\nMeny\nVi ber deg oppgi preferanser.",
                  "Rullestolbrukere kan sitte foran. Sjåføren må kunne gå om bord."):
            with self.subTest(s=s):
                self.assertFalse(notice_demo.inspect(s)["advice"])

    def test_prohibited_car_cannot_be_reintroduced_as_a_passenger_choice(self):
        for stem in ("使用禁止のエレベーター（０７号機）", "一時利用不可のエレベーター９号機",
                     "エレベーター（使用禁止の7号機）", "休止中のエレベーター（8号機）",
                     "使用禁止のエレベーター１・２号機"):
            with self.subTest(stem=stem):
                source = stem + "をご利用ください。エレベーター３号機をご使用ください。"
                row = self.parse(source)
                self.assertEqual(["3"], row["model"])
                self.assertTrue(reader.compare(row, ["3"])["hold"])
        self.assertEqual(self.parse("エレベーター2号機は使用禁止のため、３号機をご利用ください。")["model"], ["3"])

    def test_swapped_ids_do_not_cancel_out_as_a_tie(self):
        rows = [dict(id=k, expected=[k], affected=[], condition=False) for k in ("3","4")]
        def observations(choice):
            return [dict(id=k, recommendations=[choice], warned=[], available=[]) for k in ("3","4")]
        stats = works_check.changes(rows, dict(scores=dict(before=observations("3"), current=observations("4"))))
        self.assertEqual(stats["gained"]["use"], 1)
        self.assertEqual(stats["lost"]["use"], 1)
        self.assertEqual(stats["change_without_one"]["use"], [-1, 1])
