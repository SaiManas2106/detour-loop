import unittest

import assistance_review as reader
import notice_demo
from tools import read_outage


class BankTests(unittest.TestCase):
    def test_partial_service_is_not_simultaneous_downtime_or_a_detour(self):
        for pair in ("４・０８号機", "４号機、０８号機", "４号機及び０８号機"):
            for count in ("基", "台", "機"):
                with self.subTest(pair=pair, count=count):
                    s = f"🚉エレベーター（{pair}）の改修工事中は１{count}のみの運転となります。"
                    d = notice_demo.inspect(s)
                    self.assertFalse(d["affected"] or d["suggested"])
                    g = d["partial_service"][0]
                    self.assertEqual(g["ids"], ["4", "08"])
                    self.assertEqual(g["running"], 1)
                    self.assertFalse(g["rotating"])
                    self.assertTrue(reader.compare(reader.predict(s, reader.load()), [])["hold"])
                    t = s + f"\n{pair}の作業\nもう一方のエレベーターを運転します。"
                    result = notice_demo.inspect(t)
                    group = result["partial_service"][0]
                    self.assertTrue(group["rotating"])
                    self.assertIn("もう一方", t[slice(*group["rotation_span"])])
                    self.assertEqual(result["affected"], ["08", "4"])
                    self.assertFalse(result["suggested"])
                    self.assertEqual(read_outage.read(t, "copy")["partial_service"], [group])

    def test_never_transfer_other_cars_or_retracted_rotation(self):
        head = "エレベーター１・２号機の工事中は１台のみの稼働となります。"
        for extra in ("別館の３・４号機を順次点検します。", "１・２号機は交互運転しません。",
                      "\n\n１・２号機は交互に運転します。", "１・２号機の工事は延期となりました。",
                      "エスカレーター１・２号機を順次点検します。", "１・２号機は交互に運転できますか？"):
            with self.subTest(extra=extra):
                d = notice_demo.inspect(head+extra)
                self.assertFalse(d["partial_service"][0]["rotating"] or d["affected"] or d["suggested"])

    def test_operating_ids_need_an_agreeing_count(self):
        for sep in ("・", "、", "及び"):
            for counter in ("基", "台", "機"):
                s = f"エレベーター８号機は停止し、０５{sep}６号機２{counter}での運用となります。"
                d = notice_demo.inspect(s)
                self.assertEqual([a["id"] for a in d["availability"]], ["05", "6"])
                self.assertFalse(d["suggested"])
                self.assertEqual(d["affected"], ["8"])
                self.assertEqual(read_outage.read(s, "copy")["availability"], d["availability"])
        for s in ("エレベーター２・３号機１台での運転となります。",
                  "エレベーター２・３号機２台での運転は中止予定です。",
                  "業者専用エレベーター１・２号機２台での運転となります。",
                  "エレベーター２～３号機２台での運転となります。",
                  "エレベーター　エスカレーター２・３号機２台での運転となります。"):
            self.assertFalse(notice_demo.inspect(s)["availability"], s)

    def test_retain_passenger_conditions(self):
        for s in ("エレベーターの改修期間中、車いすのお客様を優先します。",
                  "エレベーターの工事中は６階への移動は階段のみです。",
                  "エレベーター点検のため、８階へお越しの場合は時間に余裕を持ってください。"):
            self.assertTrue(notice_demo.inspect(s)["conditions"])
        self.assertFalse(notice_demo.inspect("エレベーターは7階にあります。階段のみの倉庫。")["conditions"])


class LimitTests(unittest.TestCase):
    def test_action_and_literal_subject(self):
        for s, reason, token in (
            ("⚓ Har du problemer med å gå om bord, må du ha med en ledsager.", "escort", "ledsager"),
            ("Brukere av rullestol må sitte på rad 10.", "seating", "rad 10"),
            ("Vi anbefaler at reisende i rullestol møter opp tidlig.", "arrival", "møter opp"),
            ("Adkomst med rullestol går via plattformheis, maks. 250 kg.", "capacity", "250 kg"),
            ("Rullestolbrukere må bruke det anviste setet.", "seating", "setet"),
            ("Vi anbefaler at du med rullestol kommer i god tid.", "arrival", "kommer i god tid")):
            with self.subTest(text=s):
                d = notice_demo.inspect(s)
                matches = [a for a in d["advice"] if a["reason"] == reason]
                self.assertTrue(matches and d["conditions"])
                self.assertIn(token, s[slice(*matches[0]["action"])])
                self.assertTrue(s[slice(*matches[0]["audience"])].strip())
                self.assertFalse(d["suggested"] or d["passenger_cue"])

    def test_link_contact_only_when_the_next_sentence_refers_back(self):
        first = "Fartøyet har begrenset plass til rullestol."
        second = "Vi anbefaler derfor at dere tar kontakt før avreise."
        for sep in (" ", "\n"):
            d = notice_demo.inspect(first+sep+second)
            self.assertTrue(any(x["adjacent"] for x in d["advice"]))
        for sep in ("\n\n", " Kaféen er åpen. ", " Meny\n", " Parkering. "):
            self.assertFalse(notice_demo.inspect(first+sep+second)["advice"])

    def test_avoid_incidental_equipment_references(self):
        for s in ("Sjåføren må ha med ledsager når han tester rullestol.",
                  "Du må ikke ha med ledsager hvis du bruker rullestol.",
                  "Heisen tar rullestol. Maksvekt på bagasje er 20 kg.",
                  "Bussen har heis, plass til rullestol og rampe.",
                  "Vi anbefaler rullestolbrukere å bestille mat tidlig.",
                  "Rullestolbrukere kan sitte på rad 4.",
                  "Barn må sitte på rad 5. Rullestolbrukere har egen inngang.",
                  "Bruker du rullestol? Må du ha med ledsager?"):
            with self.subTest(text=s):
                self.assertFalse(notice_demo.inspect(s)["advice"])
