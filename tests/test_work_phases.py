import unittest

import assistance_review as reader
import notice_demo
import work_phases
from tools import read_outage


class PhasesTest(unittest.TestCase):
    first = "🚇 エレベーター０３号機は６月１日～８日運転停止、１１号機をご利用ください。"
    second = "エレベーター１１号機は６月９日～１５日運転停止、０３号機をご利用ください。"

    def read(self, text):
        return reader.predict(text, reader.load())

    def test_swap_same_numbers_and_reorder_without_swap(self):
        text = self.first+self.second
        changed = text.replace("１日～８日", "２日～８日")
        swap = self.first.replace("１日～８日", "９日～１５日")+self.second.replace("９日～１５日", "１日～８日")
        for draft, missing, added in ((self.first, 1, 0), (changed, 1, 1), (swap, 2, 2),
                                      (text+self.first, 0, 1), (self.second+self.first, 0, 0)):
            with self.subTest(draft=draft):
                result = notice_demo.inspect(text, draft=draft)["prose"]
                check = result["phase_check"]
                self.assertEqual((check["missing"], check["added"]), (missing, added))
                self.assertEqual(check["changed"], bool(missing or added))
                self.assertTrue(result["hold"])
                if check["changed"]:
                    self.assertEqual(result["status"], "hold")

    def test_overlapping_days_and_shared_boundary(self):
        for start, expected in (("９", []), ("８", ["03", "11"]), ("７", ["03", "11"])):
            text = self.first + self.second.replace("９日", start+"日")
            result = read_outage.read(text, "copy")
            self.assertEqual(result["overlapping_lifts"], expected)
            self.assertEqual(notice_demo.inspect(text)["overlapping_lifts"], expected)
            self.assertEqual([text[slice(*r["closed_span"])] for r in result["work_windows"]], ["０３", "１１"])
            self.assertEqual([text[slice(*r["use_span"])] for r in result["work_windows"]], ["１１", "０３"])
        for unknown in ("", "2月30日", "2027年2月29日", "1月3日~1日", "3月3日15時", "令和9年4月1日"):
            self.assertIsNone(work_phases.limits(unknown))
        self.assertIsNotNone(work_phases.limits("2028年2月29日"))
        self.assertIsNotNone(work_phases.limits("2027年12月20日~2028年1月3日"))

    def test_match_schedule_by_id_and_preserve_leading_zeros(self):
        header = "エレベーター休止期間\n０５号機 ８月２日～４日\n５号機 ９月５日～７日\n"
        tail = "５号機の工事期間中、⑫号機をご利用ください。"
        data = self.read(header+tail)
        w, = data["work_windows"]
        self.assertEqual((w["closed"], w["use"]), ("5", "12"))
        self.assertEqual([header[slice(*x)] for x in w["date_spans"]], ["９月５日～７日"])
        data = self.read(header+"５号機 １０月９日～１２日\n"+tail)
        self.assertFalse(data.get("work_windows"))
        self.assertTrue(data["condition_spans"])

    def test_only_link_adjacent_explicit_reference(self):
        a = "７月５日はエレベーター２号機が停止します。"
        b = "期間中は３号機をご利用ください。"
        w, = self.read(a+b)["work_windows"]
        self.assertEqual(a[slice(*w["date_spans"][0])], "７月５日")
        for gap in ("\n\n", "作業は中止となりました。", "次は券売機のご案内。", "売店は休業中。"):
            self.assertFalse(self.read(a+gap+b).get("work_windows"))
        self.assertFalse(self.read(a+b.replace("期間中は", "")).get("work_windows"))

    def test_unresolved_phase_is_not_a_calendar_period(self):
        text = ("２０２８年５月から１２月まで改修工事を行います。"
                "⑤号機～⑫号機の各エレベーターを順次交換します。"
                "駐車場へは⑤号機エレベーターの工事期間中、⑫号機エレベーターをご利用ください。")
        result = notice_demo.inspect(text, lift_ids="8")
        self.assertEqual(result["suggested"], ["12"])
        self.assertEqual(result["affected"], ["12", "5"])
        self.assertEqual(result["work_windows"][0]["date_spans"], [])
        self.assertEqual(result["copied"]["inside_range"], ["8"])
        self.assertTrue(result["lift_ranges"][0]["staggered"])
        self.assertTrue(result["copied"]["hold"])

    def test_do_not_build_a_pair_from_false_substitutes(self):
        for text in ("エレベーター１号機の工事期間中、貨物専用２号機をご利用ください。",
                     "エレベーター１号機の工事期間中、スタッフは２号機をご利用ください。",
                     "エレベーター３号機が休止の場合は、２号機をご利用ください。",
                     "エレベーター１号機は７月１日停止、２号機を使用しないでください。",
                     "エレベーター１号機は７月１日停止、２号機は使用可能です。",
                     "エレベーター１号機は８月１日停止、発電機２号機をご利用ください。",
                     "エレベーター１号機の工事期間中、２号機または３号機をご利用ください。",
                     "エレベーター１号機は７月２日と９月２日停止、３号機をご利用ください。"):
            self.assertFalse(self.read(text).get("work_windows"), text)

    def test_staff_requests_stairs_location_and_split_audience(self):
        for s in ("車いすのお客様はエレベーターの前で駅員にお申し出ください。",
                  "エレベーターが停止します。上階へお越しの方は階段を利用してください。",
                  "エレベーター改修工事です。期間中は東側のエレベーターをご利用ください。",
                  "電車で来場される方は\n⑦号機エレベーターのみご使用ください。",
                  "階段で通行できない方はエレベーターをご利用ください。"):
            with self.subTest(s=s):
                d = self.read(s)
                self.assertTrue(d["condition_spans"] and reader.compare(d, [])["hold"])
        for s in ("エレベーターがあります。", "エレベーターの工事は中止です。南側の階段をご利用ください。",
                  "車いすの方は\n\nエレベーターをご利用ください。", "エレベーター案内。職員専用の入口をご利用ください。"):
            self.assertEqual(reader.predict_assignments(s, reader.load())["condition_spans"], self.read(s)["condition_spans"])

    def test_split_table_is_tied_to_explicit_outage(self):
        body = "工事期間中はエレベーターが使用できなくなります。\n工事期間\n⑤号機　４月３日\n９号機\n４月６日\n"
        possible = "エレベーターを２台同時に停止する場合があります。"
        d = self.read(body+possible)
        self.assertEqual({x["id"] for x in d["affected"]}, {"5", "9"})
        self.assertFalse(d["model"])
        self.assertTrue(d["condition_spans"])
        for changed in (body.replace("使用できなくなります", "利用できます"), body.replace("４月６日", "９階")):
            self.assertFalse(self.read(changed)["affected"])
