import unittest
import unicodedata

from tools import passenger_check as check
from tools.passenger_check import reader


class PassengerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.weights = reader.load()

    def read(self, text):
        return reader.predict(text, self.weights)

    def test_staff_and_freight_copies_are_held_without_marking_an_outage(self):
        for kind, text in (("staff", "Only staff may use lift 21, but passengers can use lift 04."),
                           ("goods", "Use lift 21 for the transport of infectious waste. For passengers, use lift 04."),
                           ("staff", "Lift 21 is reserved for employees. Use lift 04."),
                           ("goods", "Use lift 21 for deliveries and lift 04 for passengers.")):
            with self.subTest(text=text):
                d = self.read(text)
                self.assertEqual(["04"], d["model"])
                self.assertEqual(["21"], [x["id"] for x in d[kind]])
                self.assertFalse(d["affected"])
                bad = reader.compare(d, ["21"])
                self.assertTrue(bad["hold"])
                self.assertEqual(["21"], bad[kind])
                draft = "Please use lift 21."
                comparison = reader.compare_draft(text, draft, d, self.read(draft))
                self.assertEqual("hold", comparison["status"])
                self.assertEqual(["21"], comparison[kind])

    def test_permissions_and_destinations(self):
        for t in ("For users going upstairs: Please use Elevator No. 8 (for staff use, temporarily available).",
                  "Passengers with goods may use lift 8.", "Use elevator 8 for access to the freight office.",
                  "Staff and passengers may use lift 8.", "Use the freight elevator 8 to reach the concourse."):
            d = self.read(t)
            self.assertEqual(["8"], d["model"], t)
            self.assertFalse(d.get("purpose_limits"), t)

    def test_repeated_id_keeps_independent_passenger_evidence(self):
        for a in ("Use lift 13 for deliveries only.", "Staff must take lift 13."):
            b = "Passengers should use lift 13."
            for t in (a + " " + b, b + " " + a):
                d = self.read(t)
                self.assertEqual(["13"], d["model"])
                self.assertEqual(t.index(b) + b.index("13"), d["evidence"]["13"][0])
                self.assertTrue(reader.compare(d, ["13"])["hold"])

    def test_non_numeric_destinations_and_limited_access(self):
        for t in ("For deliveries only, use the lift at exit 5.", "Staff only: use the lift at platform 11."):
            d = self.read(t)
            self.assertFalse(d.get("places") or d.get("access_points") or d["model"])
            self.assertTrue(reader.compare(d, [])["hold"])
        t = "Visitors may use elevator 08 with a staff escort."
        draft = "Use lift 08."
        d = self.read(t)
        self.assertEqual(["08"], d["model"])
        self.assertEqual(["08"], reader.compare_draft(t, draft, d, self.read(draft))["qualifier"]["omitted"])

    def test_no_ranges_or_unavailable_instructions(self):
        for text in ("使用禁止のエレベーター（7号機）をご利用ください。", "職員専用のエレベーター（3号機）をご利用ください。",
                     "엘리베이터 2호기를 이용하지 마세요.", "請勿使用2號電梯。", "승강기 3~9호기를 이용해 주세요.",
                     "請使用員工專用的8號電梯。", "請使用員工專用的９號電梯。", "Do not use the lift behind the gates at platform 6."):
            d = self.read(text)
            self.assertFalse(d.get("access_points") or d["model"], text)

    def test_multilingual_evidence_with_unicode_offsets(self):
        for t, ids in (("🚉 ２号機（手前）のエレベーターをご使用ください。", ["2"]),
                       ("出発 → ３号機のエレベーターをご利用ください。", ["3"]),
                       ("🚉 승강기 ０２호기 또는 １２호기를 이용하시기 바랍니다.", ["02", "12"]),
                       ("請使用９號電梯。", ["9"])):
            d = self.read(t)
            self.assertEqual(ids, d["model"], t)
            for k in ids:
                self.assertEqual(k, unicodedata.normalize("NFKC", t[slice(*d["evidence"][k])]))

    def test_keep_the_platform_number_and_no_walking_destination(self):
        text = "For step-free access, take the lift on the opposite platform 09 and walk to platform 4."
        d = self.read(text)
        self.assertFalse(d["model"])
        self.assertEqual(["opposite platform 09"], [p["key"] for p in d["access_points"]])
        self.assertTrue(d["access_points"][0]["restriction"])
        draft = text.replace("09", "4")
        self.assertEqual("changed", reader.compare_draft(text, draft, d, self.read(draft))["status"])

    def test_registered_comparison(self):
        rows, results = check.synthetic()
        check.compare(rows, results)
        self.assertEqual(184, len(rows))
        now = check.measure(rows, results["current"])
        self.assertEqual([88, 0, 0], [now[k] for k in ("correct", "extra", "missed")])
        for kind, n in (("locations", 24), ("staff", 32), ("goods", 32), ("conditional", 28)):
            self.assertEqual([n, 0, 0], now[kind])
        rows = check.earlier()
        saved = check.audit.read("assistance-passenger-retest")
        check.compare(rows, saved)
        now = check.measure(rows, saved["current"])
        self.assertEqual([9, 0, 0], [now[k] for k in ("correct", "extra", "missed")])
        self.assertEqual([4, 0, 0], now["locations"])
        self.assertEqual([4, 0, 0], now["conditional"])

    def test_registered_first_pass_includes_misses(self):
        rows = check.fresh()
        results = check.audit.read("assistance-passenger-results")
        check.compare(rows, results)
        self.assertEqual(19, len(rows))
        for key, extras in (("before", 4), ("current", 1)):
            scores = check.measure(rows, results[key])
            self.assertEqual([7, extras, 5], [scores[k] for k in ("correct", "extra", "missed")])
            self.assertEqual(4, scores["unflagged"])
            self.assertEqual([0, 0, 4], scores["conditional"])
            self.assertEqual([2, 0, 0], scores["locations"])
        self.assertEqual([2, 1, 0], check.measure(rows, results["current"])["staff"])
        self.assertEqual([2, 0, 1], check.measure(rows, results["current"])["goods"])
