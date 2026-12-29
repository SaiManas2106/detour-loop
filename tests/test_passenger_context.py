import unittest

from tools import contexts_check as check
from tools.contexts_check import reader


class ContextTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.weights = reader.load()

    def read(self, text):
        return reader.predict(text, self.weights)

    def test_inventory_and_reported_change_of_audience(self):
        text = ("The hotel has three lifts (lift 7, lift 09 and lift 12), with signs indicating that "
                "lift 7 is reserved for staff, while guests are directed to take lift 09.")
        d = self.read(text)
        self.assertEqual(["09"], d["model"])
        self.assertEqual(text.rindex("09"), d["evidence"]["09"][0])
        self.assertEqual(["7"], [p["id"] for p in d["staff"]])
        self.assertTrue(reader.compare(d, ["7"])["hold"])
        self.assertTrue(d["condition_spans"])

    def test_time_bounds_do_not_disappear(self):
        d = self.read("Elevators No. 8 and No. 9 will be closed from 11 pm to 6 am. Use lift 05.")
        self.assertEqual(["05"], d["model"])
        self.assertEqual(["8", "9"], sorted({i["id"] for i in d["affected"]}))
        self.assertTrue(d["status_limits"] and reader.compare(d, ["05"])["hold"])
        self.assertFalse(self.read("Between 9 and 11, lift 07 may be unavailable.")["affected"])
        self.assertTrue(self.read("During the repair works, use lift 05.")["condition_spans"])

    def test_loading_activity_is_distinct_from_equipment_type(self):
        d = self.read("搬入には荷物用エレベーター（５号機）を使用してください。")
        self.assertFalse(d["model"])
        self.assertEqual(["5"], [i["id"] for i in d["goods"]])
        self.assertEqual(["5"], self.read("乗客は荷物用エレベーター（５号機）をご利用ください。")["model"])

    def test_korean_steps_and_controls(self):
        d = self.read("2번 출구에서 11호기 수직형 엘리베이터 이용")
        self.assertEqual(["11"], d["model"])
        for t in ("2층에서 11호기 엘리베이터 이용 불가", "직원 전용 11호기 엘리베이터 이용", "5~9호기 엘리베이터 이용"):
            self.assertFalse(self.read(t)["model"], t)

    def test_shared_suffix_and_scope(self):
        s = "館内８號電梯暫停使用。請改搭７、９號電梯。"
        d = self.read(s)
        self.assertEqual(["7", "9"], d["model"])
        self.assertEqual(["8"], [r["id"] for r in d["affected"]])
        for t in ("請勿搭乘７、８號電梯。", "請搭乘７至８號電梯。"):
            self.assertFalse(self.read(t)["model"])
        d = self.read("如果7號電梯暫停使用，請改搭8號電梯。")
        self.assertFalse(d["affected"])
        self.assertEqual(["8"], d["model"])
        self.assertTrue(d["condition_spans"])

    def test_first_predictions_unchanged(self):
        results = check.audit.read("assistance-contexts-retest")
        self.assertEqual(check.audit.read("assistance-passenger-results")["current"], results["before"])
        scores = check.check.measure(check.check.fresh(), results["current"])
        self.assertEqual([12, 0, 0, 4], [scores[k] for k in ("correct", "extra", "missed", "warnings")])
        self.assertEqual([4, 0, 0], scores["conditional"])
        self.assertEqual([2, 0, 0], scores["staff"])
        self.assertEqual([3, 0, 0], scores["goods"])

    def test_second_check_excludes_prior_and_related_operators(self):
        labels = check.check.fresh(followup=True)
        rows, results = check.transfer(labels, check.audit.read("assistance-contexts-results"))
        self.assertEqual(13, len(rows))
        self.assertEqual([[]], [r["expected"] for r in rows if r["section"] == "new"])
        self.assertEqual([r["id"] for r in rows], [r["id"] for r in results["current"]])
        check.check.compare(rows, results)
        for key, extras in [("before", 2), ("current", 1)]:
            scores = check.check.measure(rows, results[key])
            self.assertEqual([6, extras, 6], [scores[k] for k in ("correct", "extra", "missed")])
        key = check.check.bench.printed_key
        self.assertEqual(["AB04", "1-04", "2 4"], [key(x) for x in ("AB 04", "1-04", "2 4")])
