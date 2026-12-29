from copy import deepcopy
import unittest

import assistance_review as reader
import notice_demo
from tools import read_outage, window_check as check
import work_windows


class WorkPeriods(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.weights = reader.load()

    def read(self, text):
        return reader.predict(text, self.weights)

    def test_reverse_schedule_stays_two_distinct_directions(self):
        for a, b in (("071", "082"), ("82", "9"), ("9", "071")):
            first = f"南側（{a}號）電梯將於10月2日至10月4日停用，請改搭北側（{b}號）電梯。"
            second = f"北側（{b}號）電梯將於11月6日至11月8日維修，請改搭南側（{a}號）電梯。"
            for left, right, order in ((first, second, [a, b]), (second, first, [b, a])):
                text = left + "\n" + right
                result = self.read(text)
                self.assertEqual(order, [w["closed"] for w in result["work_windows"]])
                self.assertEqual(order[::-1], [w["use"] for w in result["work_windows"]])
                self.assertEqual(sorted(order), result["model"])
                self.assertEqual([], result["conflicts"])
                self.assertEqual([], result["affected"])
                self.assertTrue(reader.compare(result, order)["hold"])
                self.assertEqual("manual", reader.compare_draft(text, text, result, result)["status"])
            for fragment, closed, recommended in ((first, a, b), (second, b, a)):
                result = self.read(fragment)
                self.assertEqual([recommended], result["model"])
                self.assertEqual([closed], reader.compare(result, [closed])["affected"])
                self.assertEqual([], reader.compare(result, [recommended])["affected"])

    def test_non_ascii_spans_and_no_made_up_confidence(self):
        text = "🚈 西侧（０８ 号）电梯将于２０２８年８月２日停用，请改乘东侧（０２号）电梯。"
        data = read_outage.read(text, "copy")
        item, = data["work_windows"]
        self.assertEqual(("08", "02"), (item["closed"], item["use"]))
        for key, raw in (("use_span", "０２"), ("closed_span", "０８")):
            start, end = item[key]
            self.assertEqual(raw, text[start:end])
        self.assertEqual(["２０２８年８月２日"], [text[a:b] for a, b in item["date_spans"]])
        self.assertIn("dated", data["review"])
        self.assertEqual(reader.predict_before_windows(text, self.weights)["scores"], data["candidates"])

    def test_same_phase_conflict_not_erased(self):
        s = "西側（10號）電梯將於7月3日維修，請改搭東側（10號）電梯。"
        self.assertEqual(["10"], [x["id"] for x in self.read(s)["conflicts"]])

    def test_reject_weak_evidence(self):
        for bad in ("若", "員工專用", "可能", "禁止", "貨物", "消防", "請問", "出口"):
            s = f"{bad}12號電梯於9月1日施工，請改搭21號電梯。"
            self.assertNotIn("work_windows", self.read(s))
        for s in ("12號電梯施工，請改搭21號電梯。",
                  "12號電梯9月1日照常開放，施工期間請改搭21號電梯。",
                  "12號電梯9月1日施工，請勿改搭21號電梯。",
                  "12號電梯9月1日施工，請改搭21號電梯或23號電梯。",
                  "12號電梯9月1日施工。請改搭21號電梯。",
                  "11~12號電梯9月1日施工，請改搭21號電梯。",
                  "1.2號電梯9月1日施工，請改搭21號電梯。",
                  "12號電梯9月1日施工，請改搭21號電梯？",
                  "12號電梯9月1日施工，請改搭21號電扶梯。"):
            self.assertEqual([], list(work_windows.windows(s)), s)

    def test_only_the_lift_row_can_bind_to_its_status(self):
        subject = "エレベーターNo.０９号機改修工事"
        end = "7月11日\nエレベーターは使用停止です。"
        data = self.read(subject + end)
        self.assertEqual(["09"], [hit["id"] for hit in data["affected"]])
        self.assertTrue(data["condition_spans"])
        for middle in ("完了", "中止", "の場合", "。", "\nエスカレーター更新工事\n", "\n別の号機\n"):
            self.assertFalse(list(work_windows.schedule(subject + middle + end)))
        self.assertFalse(list(work_windows.schedule("エスカレーターNo.09号機更新工事" + end)))
        self.assertFalse(list(work_windows.schedule(subject + "7月11日 エレベーターが使用不可となりません。")))

    def test_desk_highlights_the_local_role_at_each_occurrence(self):
        source = "🚇 " + dict(notice_demo.EXAMPLES)["Alternating closure dates"]
        report = notice_demo.inspect(source, lift_ids="19")
        self.assertTrue(report["copied"]["hold"])
        self.assertEqual([], report["affected"])
        self.assertEqual([("affected", "07"), ("suggested", "19"),
                          ("affected", "19"), ("suggested", "07")],
                         [(m["role"], source[slice(*m["span"])]) for m in report["marks"]])
        self.assertEqual([["2027年3月2日", "3月4日"], ["2027年3月5日", "3月8日"]],
                         [[source[slice(*d)] for d in w["date_spans"]] for w in report["work_windows"]])
        self.assertEqual([], notice_demo.inspect("Use elevator 19.")["work_windows"])

    def test_follow_up_is_not_a_passenger_operator_estimate(self):
        labels = check.labels(confirm=True)
        report = check.audit.read("assistance-revision-results")
        self.assertTrue(all("outside direct operator outages" in row["review"] for row in labels))
        self.assertFalse(check.regional.lost(labels, report["before"], report["current"]))
        measures = check.regional.summarize(labels, report["current"])
        groups = {k.split("/")[0]: v["all"] for k, v in measures.items()}
        self.assertEqual(4, len(groups))
        self.assertEqual(10, groups["association"]["n"])
        self.assertIsNone(groups["association"]["precision"])
        self.assertEqual(0, groups["association"]["extra_affected"])
        self.assertEqual(2, groups["conditional"]["correct"])
        self.assertEqual(1, groups["availability"]["missed"])
        self.assertEqual(4, groups["unnamed"]["unflagged"])

    def test_document_and_clause_counts_are_separate(self):
        labels = check.labels()
        first, retest = [check.audit.read("assistance-windows-" + k) for k in ("first", "retest")]
        self.assertTrue(all(x["review"] for x in labels))
        for record, counts in ((first, (1, 0, 3, 0, 4)), (retest, (4, 0, 0, 2, 2))):
            stats = check.regional.measure(list(zip(labels, record["documents"], strict=True)))
            self.assertEqual(counts, tuple(stats[k] for k in ("correct", "extra", "missed", "warnings", "unflagged")))
        self.assertEqual((3, 0, 0), check.assignments(labels, retest["documents"]))
        broken = deepcopy(retest["documents"])
        broken[0]["windows"][0]["use"] = "99"
        self.assertEqual((2, 1, 1), check.assignments(labels, broken))
        broken.reverse()
        with self.assertRaises(ValueError):
            check.assignments(labels, broken)
